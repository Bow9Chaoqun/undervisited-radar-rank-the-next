#!/usr/bin/env python3
"""Undervisited Radar: rank games under 25,000 visits by breakout probability.

Model: a mechanistic growth projection. Each game's 14-day series is fit
robustly in log space (single-day spikes are truncated, not extrapolated).
Future 30-day visits are projected as level * F(g, D), where g is the
shrunk log-growth rate and D is a growth duration driven by staying-power
signals (favorite rate, session length). A lognormal noise model turns the
projection into P(reach 100,000). Games aged <=6 days use a ridge regression
on launch features instead. A small late-riser mixture covers flat games
that start rising after the snapshot. The pick list length (0..10) is
chosen by exact dynamic programming maximizing expected points over week
kinds (zero/quiet/normal/viral, inferred from established games' drift)
and the 0.2/0.4/0.6 score bars.
"""
import json
import math
import os
import sys

# --- fitted parameters (offline fit on the 12 public practice snapshots) ---
# mech: [a0,a1,a2,a3, c_week, s0_shrink, blend_gr, lshift, gw_w], sigma_beta
MECH = [
    ([0.75449, 1.92252, 0.7323, 0.17805, 0.45309, 0.48577, 0.08041, 0.10031, -0.74056],
     [0.46616, 1.2657, -0.06929]),
    ([0.83111, 1.57489, 0.62005, 0.08524, 0.28166, 0.49151, -0.00626, 0.06014, -0.05048],
     [0.44538, 1.57387, -0.03389]),
]
NEW_BETA = [2.58795, 0.20878, -0.81247, 0.82606, 0.82925, 0.30734, 1.10943,
            0.31282, 0.61728, -0.58297, 0.17892, 0.40572, -0.17487]
NEW_SIG3 = 0.8574
NEW_SIG46 = 0.7705
NEW_CAP = math.log(1100)

W = [1.0 / math.log2(i + 1) for i in range(1, 11)]
WCUM = [0.0]
for _v in W:
    WCUM.append(WCUM[-1] + _v)
KINDS = [("zero", -0.0232, (0, 0), 2 / 17), ("quiet", -0.0101, (2, 4), 6 / 17),
         ("normal", 0.0010, (4, 8), 3 / 17), ("viral", 0.0265, (11, 18), 6 / 17)]


def lsfit(ys):
    n = len(ys)
    if n < 2:
        return (ys[0] if ys else 0.0), 0.0
    mx = (n - 1) / 2
    my = sum(ys) / n
    den = sum((i - mx) ** 2 for i in range(n))
    s = sum((i - mx) * (y - my) for i, y in enumerate(ys)) / den if den else 0.0
    return my - s * mx, s


def robust_trend(a):
    m = len(a)
    ys = [math.log(x + 1) for x in a]
    jump = 1.0
    jump_i = -1
    for i in range(1, m):
        r = a[i] / max(a[i - 1], 1)
        if r > jump:
            jump = r
            jump_i = i
    spike = jump >= 5.0
    seg = list(range(jump_i)) if (spike and jump_i >= 3) else list(range(m))
    for _ in range(3):
        if len(seg) < 3:
            break
        b, s = lsfit([ys[i] for i in seg])
        newseg = []
        changed = False
        for j, i in enumerate(seg):
            if ys[i] - (b + s * j) > 1.1 and len(seg) > 3:
                changed = True
            else:
                newseg.append(i)
        seg = newseg
        if not changed:
            break
    b, s = lsfit([ys[i] for i in seg])
    if spike and jump_i >= 3:
        last_j = len(seg) - 1  # level at last pre-spike day; never extrapolate over a spike
    else:
        last_j = (len(seg) - 1) + (m - 1 - seg[-1])
    L = max(math.exp(b + s * last_j) - 1, 0.5)
    if len(seg) >= 3:
        _, gr = lsfit([ys[i] for i in seg[-7:]])
        half = max(2, len(seg) // 2)
        _, ge = lsfit([ys[i] for i in seg[:half]])
    else:
        gr = s
        ge = s
    resid = [ys[i] - (b + s * j) for j, i in enumerate(seg)]
    if len(resid) > 1:
        mu = sum(resid) / len(resid)
        rstd = math.sqrt(sum((x - mu) ** 2 for x in resid) / len(resid))
    else:
        rstd = 0.3
    return s, L, gr, ge, spike, rstd


def game_feats(g, w):
    d = g.get("daily_visits") or [0]
    age = int(g.get("days_since_release") or len(d))
    nd = len(d)
    m = min(age, nd)
    a = d[nd - m:] if m < nd else list(d)
    s, L, gr, ge, spike, rstd = robust_trend(a)
    visits = int(g.get("visits") or 0)
    favr = (g.get("favorites") or 0) / max(visits, 1)
    sess = float(g.get("avg_session_min") or 0.0)
    mean_a = sum(a) / len(a)
    last3 = sum(a[-3:]) / min(3, len(a))
    ys = [math.log(x + 1) for x in a]
    wt = [0.82 ** (len(a) - 1 - i) for i in range(len(a))]
    sw = sum(wt)
    mx = sum(wi * i for i, wi in enumerate(wt)) / sw
    my = sum(wi * y for wi, y in zip(wt, ys)) / sw
    den = sum(wi * (i - mx) ** 2 for wi, i in zip(wt, range(len(a))))
    gw = sum(wi * (i - mx) * (y - my) for wi, i, y in zip(wt, range(len(a)), ys)) / max(den, 1e-9)
    if spike:
        gw = s
    return {"g": s, "gr": gr, "ge": ge, "gw": gw, "L": L, "rstd": rstd,
            "favr": favr, "sess": sess, "w": w, "logmean": math.log(mean_a + 1),
            "loglast3": math.log(last3 + 1), "m": m, "age": age, "vis": visits}


def week_drift(games):
    slopes = []
    for g in games:
        if (g.get("visits") or 0) >= 25000:
            _, s = lsfit([math.log(x + 1) for x in (g.get("daily_visits") or [0])])
            slopes.append(s)
    if not slopes:
        for g in games:
            _, s = lsfit([math.log(x + 1) for x in (g.get("daily_visits") or [0])])
            slopes.append(s)
    if not slopes:
        return 0.0
    slopes.sort()
    n = len(slopes)
    return slopes[n // 2] if n % 2 else 0.5 * (slopes[n // 2 - 1] + slopes[n // 2])


def Fsum(g, D):
    Di = int(D)
    if Di < 0:
        Di = 0
    if Di > 30:
        Di = 30
    if abs(g) < 1e-9:
        s1 = float(Di)
    else:
        eg = math.exp(g)
        s1 = eg * (eg ** Di - 1) / (eg - 1)
    return s1 + (30 - Di) * math.exp(g * D)


def norm_cdf(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def breakout_p(f):
    need = 100000 - f["vis"]
    if need <= 0:
        return 0.999
    w = f["w"]
    if f["age"] <= 6:
        lm = f["logmean"]
        x = [1.0, lm, max(0.0, lm - NEW_CAP), f["loglast3"], f["favr"] * 10,
             f["sess"] / 10, w * 10, f["g"] if f["m"] >= 3 else 0.0,
             f["loglast3"] - lm, f["favr"] * 10 * lm / 7.0,
             1.0 if f["age"] <= 2 else 0.0,
             f["g"] * f["loglast3"] if f["m"] >= 3 else 0.0,
             1.0 if (f["m"] >= 2 and f["g"] < -0.05) else 0.0]
        mu = sum(b * xi for b, xi in zip(NEW_BETA, x))
        sig = max(NEW_SIG3 if f["age"] <= 3 else NEW_SIG46, 0.5)
        p = norm_cdf((mu - math.log(need)) / sig)
    else:
        zf = (f["favr"] - 0.05) * 20
        zs = (f["sess"] - 13) / 6
        zs_logit = []
        for params, sb in MECH:
            a0, a1, a2, a3, c, s0, blend, lshift, gww = params
            D = 2 + 26 / (1 + math.exp(-(a0 + a1 * zf + a2 * zs + a3 * (f["gr"] - f["ge"]) * 5)))
            gobs = (1 - blend - gww) * f["g"] + blend * f["gr"] + gww * f["gw"]
            geff = max(-0.08, min(s0 * gobs + c * w, 0.45))
            mu = math.log(f["L"]) + math.log(Fsum(geff, D)) + lshift
            sig = max(sb[0] + sb[1] * max(geff, 0.0) + sb[2] * f["rstd"], 0.35)
            pc = norm_cdf((mu - math.log(need)) / sig)
            pc = min(max(pc, 1e-6), 1 - 1e-6)
            zs_logit.append(math.log(pc / (1 - pc)))
        z = sum(zs_logit) / len(zs_logit)
        p = 1 / (1 + math.exp(-max(-30.0, min(30.0, z))))
    pi = 0.012 / (1 + math.exp(-(w + 0.015) / 0.008))
    p_late = norm_cdf((math.log(130000) - math.log(need)) / 0.75)
    return min(max((1 - pi) * p + pi * p_late, 0.0005), 0.999)


def kind_post(w, sigma=0.0055):
    ps = [prior * math.exp(-0.5 * ((w - mu) / sigma) ** 2) for _, mu, _, prior in KINDS]
    s = sum(ps)
    return [p / s for p in ps]


def poisson_binom_trunc(ps, cap=18):
    dist = [1.0]
    for p in ps:
        nd = [0.0] * min(len(dist) + 1, cap + 1)
        for i, v in enumerate(dist):
            nd[i] += v * (1 - p)
            if i + 1 <= cap:
                nd[i + 1] += v * p
        dist = nd
    return dist


def _cdf(dist):
    out = []
    s = 0.0
    for v in dist:
        s += v
        out.append(s)
    return out


def _ple(cdf, r):
    """P(X <= r) for integer r, from a truncated CDF list."""
    if r < 0:
        return 0.0
    if r >= len(cdf):
        return cdf[-1] if cdf else 0.0
    return cdf[r]


def _jmax(S, bar):
    """Largest denom index j in 0..10 with S >= bar * WCUM[j]."""
    lim = S / bar
    j = 0
    for jj in range(0, 11):
        if WCUM[jj] <= lim:
            j = jj
    return j


def choose_k(ranked, w):
    kp = kind_post(w)
    best_k = 0
    best_ep = -1.0
    for k in range(0, 11):
        picks = ranked[:k]
        rest = ranked[k:]
        state = {0.0: [1.0]}
        for i, (_, p) in enumerate(picks):
            ns = {}
            for S, bl in state.items():
                tgt = ns.setdefault(S, [0.0] * (len(bl) + 1))
                for bb, v in enumerate(bl):
                    tgt[bb] += v * (1 - p)
                tgt2 = ns.setdefault(S + W[i], [0.0] * (len(bl) + 1))
                for bb, v in enumerate(bl):
                    tgt2[bb + 1] += v * p
            state = ns
        cdf = _cdf(poisson_binom_trunc([p for _, p in rest]))
        # Flatten (S, bp, prob) once; per bar precompute jmax per S.
        flat = [(S, bp, v) for S, bl in state.items() for bp, v in enumerate(bl) if v > 0]
        jmaxes = {bar: {S: _jmax(S, bar) for S, _, _ in flat} for bar in (0.2, 0.4, 0.6)}
        ep = 0.0
        for (kname, _mu, (lo, hi), _prior), pk in zip(KINDS, kp):
            if pk < 1e-9:
                continue
            if kname == "zero":
                ep += pk * (5.0 if k == 0 else 0.0)
                continue
            if k == 0:
                continue
            pbar = [0.0, 0.0, 0.0]
            totw = 0.0
            for S, bp, v in flat:
                pin = _ple(cdf, hi - bp) - _ple(cdf, lo - bp - 1)
                totw += v * pin
                for bi, bar in enumerate((0.2, 0.4, 0.6)):
                    jm = jmaxes[bar][S]
                    if jm < k:
                        continue
                    if jm >= 10:
                        pbar[bi] += v * pin
                    else:
                        top = min(jm, hi) - bp
                        pbar[bi] += v * max(0.0, _ple(cdf, top) - _ple(cdf, lo - bp - 1))
            if totw <= 0:
                # Fallback: unconditioned on kind range, B >= 1.
                pbar = [0.0, 0.0, 0.0]
                totw = 0.0
                for S, bp, v in flat:
                    pge1 = _ple(cdf, 10 ** 9) - _ple(cdf, -bp)
                    totw += v * pge1
                    for bi, bar in enumerate((0.2, 0.4, 0.6)):
                        jm = jmaxes[bar][S]
                        if jm < k:
                            continue
                        if jm >= 10:
                            pbar[bi] += v * pge1
                        else:
                            pbar[bi] += v * (_ple(cdf, jm - bp) - _ple(cdf, -bp))
            if totw > 0:
                ep += pk * 6.0 * sum(x / totw for x in pbar) / 3.0
        if ep > best_ep:
            best_ep = ep
            best_k = k
    return best_k


def solve(snap):
    games = snap.get("games") or []
    w = week_drift(games)
    ranked = []
    for g in games:
        if (g.get("visits") or 0) >= 25000:
            continue
        f = game_feats(g, w)
        ranked.append((g.get("id"), breakout_p(f)))
    ranked = [(gid, p) for gid, p in ranked if gid]
    ranked.sort(key=lambda t: (-t[1], t[0]))
    k = choose_k(ranked, w)
    return [gid for gid, _ in ranked[:k]]


def main():
    jobs = []
    if len(sys.argv) >= 3:
        jobs.append((sys.argv[1], sys.argv[2]))
    elif os.path.isdir("/input"):
        for name in sorted(os.listdir("/input")):
            if name.endswith(".in"):
                jobs.append(("/input/" + name, "/output/" + name[:-3] + ".out"))
    for inp, outp in jobs:
        with open(inp, "rb") as fh:
            snap = json.loads(fh.read().decode("utf-8-sig"))
        picks = solve(snap)
        os.makedirs(os.path.dirname(outp) or ".", exist_ok=True)
        with open(outp, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"ranked": picks}) + "\n")


if __name__ == "__main__":
    main()
