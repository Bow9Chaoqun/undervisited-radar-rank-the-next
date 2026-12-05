# Undervisited Radar v3
#
# For each weekly snapshot of games, rank the undervisited games (visits
# below 25k) most likely to break out (reach 100k visits), and choose how
# many to name.  The score for a named list is the discounted gain of its
# hits (rank i pays 1/log2(i+1)) divided by the cumulative discount of
# max(k, min(t, 10)), where k picks are named and t games broke out; a
# zero-breakout week pays 1.0 only for an empty list.  The hidden set is
# scored at pass bars 0.2/0.4/0.6, so the bot maximises expected pass
# points rather than raw expected score.
#
# Method, in outline:
#   1. Per game, clean one-day spikes from the daily-visit series and fit
#      a flat-head + log-linear growth episode (best split point).  From
#      that fit come the level, slope, episode age and 30-day projection
#      features (42 in total).
#   2. A ridge "margin" model predicts log future visits; the margin over
#      the 100k threshold feeds logistic heads for breakout probability
#      (full, margin-only, pairwise-rank and young-game variants).
#   3. A week model turns the margins into a posterior over week types
#      (zero / quiet / normal / viral), blending a zero-week logistic
#      head with Gaussian class centres on six week features.
#   4. Picks are ranked by a posterior-dependent mix of the heads, and
#      the pick count k is chosen by an exact expected-points DP over
#      the (hits, gain) distribution.  A quiet-week guard caps k=3 down
#      to k=2 when the third pick still looks strong: with t=2 breakouts
#      a 0.6 pass needs both hits in the top two ranks, so the third
#      pick only dilutes the denominator there.
#
# All fitted weights ship in one base85 blob of 166 int16 values
# (scale 2000): RW42 WRY15 WF21 WM3 WP21 WY12 WZ6 MU5 SD5 KM6 KS6
# CE18 KV6.  The program is pure stdlib and deterministic.
import base64
import json
import math
import os
import struct

lg = math.log
ex = math.exp

# Rank gains x200 (round(200/log2(i+1))) and their cumulative sums /200,
# i.e. the score denominator table Dcum[max(k, min(t, 10))].
GAIN = [200, 126, 100, 86, 77, 71, 67, 63, 60, 58]
DCUM = [0, 1.0, 1.63093, 2.13093, 2.561606, 2.948459, 3.304666, 3.638,
        3.953465, 4.254495, 4.543559]
# Feature index subsets: SUB feeds the logistic/pair heads, YI the young
# head, YRI the young ridge margin.
SUB = [11, 12, 0, 16, 17, 18, 19, 4, 5, 22, 24, 30, 35, 36, 37, 39, 40]
YI = [0, 24, 11, 12, 13, 35, 4, 6, 22, 25]
YRI = [0, 1, 2, 35, 24, 25, 11, 12, 13, 4, 6, 22, 9, 36]
# Week-type prior (zero, quiet, normal, viral) from the practice mix.
PRIOR = (2 / 17, 6 / 17, 3 / 17, 6 / 17)

_BLOB = ('p#gsWng1FA_W;HMW&qy-vH?8;Bma^Ah5&5;D*!V9NdcSyApx@i$o@e4#sWbAhW-HnTmLrzX8>9N^!^h7_XchN$^J+GL;A@8rT?k^WB&qEQUpo=N&iU!wfh|cOahhx-v99YAN}kDrU0b?Uq(m?5d${{0tIRUzW&|+VgZW(^8UB|vIPkKRsUN5J^!2jkN-3Pwf~d;M-B@9)&2nmNddV7H3T68QU3V<<^V(h{QesLa09IU3I6Z@!2e?ZJpW4oIR5|ucM1&x;`==VqX9hsO8{W{Rr=QeYXQpyFZBZYjr#QczWN;Lt_6<}==X{Ha^?#QR|n<_lLD#%i~Sih1QW9f2{+06BnUki+Xli3QW4q-DEp@QfcaGZcljgxO8b5Ni~W4}o&fv%nF%EdP73J<P6#Rq;R0*{4*_BXr30h`')
_vals = [v / 2000 for v in struct.unpack('<166h', base64.b85decode(_BLOB))]
_parts = []
_off = 0
for _n in (42, 15, 21, 3, 21, 12, 6, 5, 5, 6, 6, 18, 6):
    _parts.append(_vals[_off:_off + _n])
    _off += _n
RW, WRY, WF, WM, WP, WY, WZ, MU, SD, KM, KS, _CE, KV = _parts
CE = [_CE[0:6], _CE[6:12], _CE[12:18]]


def sigmoid(z):
    return 1 / (1 + ex(-max(-30.0, min(30.0, z))))


def dot(u, v):
    return sum(a * b for a, b in zip(u, v))


def log1p(a):
    return lg(a + 1)


def median(a):
    s = sorted(a)
    n = len(s)
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def clean_spikes(w):
    # Replace one-day spikes by the median of their neighbours (2 passes).
    w = list(w)
    for _ in range(2):
        for i in range(len(w)):
            nb = w[max(0, i - 2):i] + w[i + 1:i + 3]
            if nb and w[i] > 3.5 * median(nb) + 25:
                w[i] = median(nb)
    return w


def fit_episode(w):
    # Best split of log-visits into a flat head and a log-linear episode.
    # Squared errors are capped at 1 so a single odd day cannot dominate;
    # a split away from 0 pays a small penalty.  Returns the fitted level
    # on the last day, the daily log-slope and the split index.
    n = len(w)
    y = [log1p(v) for v in w]
    sy = [0.0]
    sxy = [0.0]
    for i, v in enumerate(y):
        sy.append(sy[-1] + v)
        sxy.append(sxy[-1] + i * v)
    best = None
    for s in range(n):
        if s >= 2:
            m0 = median(y[:s])
            err = sum(min((v - m0) ** 2, 1) for v in y[:s])
        else:
            err = 0
        if n - s >= 2:
            m = n - s
            sx = (s + n - 1) * m / 2
            dn = m * ((n * (n - 1) * (2 * n - 1)
                       - s * (s - 1) * (2 * s - 1)) / 6) - sx * sx
            b1 = (m * (sxy[n] - sxy[s]) - sx * (sy[n] - sy[s])) / dn if dn > 0 else 0
            b0 = ((sy[n] - sy[s]) - b1 * sx) / m
            err += sum(min((y[i] - b0 - b1 * i) ** 2, 1) for i in range(s, n))
        else:
            b0, b1 = y[-1], 0
        pen = err + (0.15 if s else 0)
        if best is None or pen < best[0]:
            best = (pen, s, b0, b1)
    _, s, b0, b1 = best
    return max(ex(b0 + b1 * (n - 1)) - 1, 0), b1, s


def bisect_root(f, lo, hi, it=30):
    flo = f(lo)
    for _ in range(it):
        mi = (lo + hi) / 2
        if flo * f(mi) <= 0:
            hi = mi
        else:
            lo = mi
            flo = f(mi)
    return (lo + hi) / 2


def game_feats(g):
    # 42 trajectory features for one game, plus its age in days.
    d = g.get("daily_visits") or [0]
    age = max(int(g.get("days_since_release") or len(d)), 1)
    w = d[-min(age, 14):] if age < 14 else list(d)
    n = len(w)
    cw = clean_spikes(w)
    sw = sum(cw)
    last = cw[-1]
    if n >= 3:
        level, slope, split = fit_episode(cw)
    elif n == 2:
        level = last
        slope = lg((last + 1) / (cw[0] + 1))
        split = 0
    else:
        level, slope, split = last, 0.0, 0
    med3 = median(cw[-3:]) if n >= 3 else last
    level = min(max(level, .4 * med3), 2.5 * med3 + 5) if med3 > 0 else max(level, 0.0)
    ep_age = float(n - 1 - split)
    visits = g.get("visits") or 0
    if split == 0 and slope > .03 and age >= 14:
        # The whole window is one episode: recover its true age from the
        # visits integral (area under the exponential back to release).
        gap_now = level * age - visits
        def resid(mi):
            l0 = level * ex(-slope * mi)
            return l0 * max(age - mi, 0) + (level - l0) / slope - visits
        if gap_now * ((level - level * ex(-slope * age)) / slope - visits) < 0:
            ep_age = bisect_root(resid, 0.0, float(age), 25)
        else:
            ep_age = 14.0
    def slope_m(m):
        return fit_episode(cw[-m:])[1] if n >= m else slope
    s7 = slope_m(7)
    y = [log1p(vv) for vv in cw]
    if n >= 3:
        my = sum(y) / n
        mx = (n - 1) / 2
        dn = sum((i - mx) ** 2 for i in range(n))
        b1 = sum((i - mx) * (y[i] - my) for i in range(n)) / dn if dn > 0 else 0.0
        resid_sd = math.sqrt(max(sum(vv * vv for vv in y) / n - my * my
                                 - b1 * b1 * dn / n, 0.0))
        s3 = (y[-1] - y[-3]) / 2
    else:
        resid_sd = .3
        s3 = slope
    fav = (g.get("favorites") or 0) / max(visits, 1.0)
    sess = g.get("avg_session_min") or 0
    head3 = median(cw[:3]) if n >= 3 else cw[0]
    eff = slope * sw / (sw + 60)
    need = 10 ** 5 - visits
    ln_need = lg(need)
    def project(gg, horizon):
        # Visits over the next 30 days: growth for `horizon` days, then flat.
        if abs(gg) < 1e-9:
            return level * 30
        return level * ((ex(gg * (horizon + 1)) - ex(gg)) / (ex(gg) - 1)
                        + (30 - horizon) * ex(gg * horizon))
    margins = [log1p(project(eff, h)) - ln_need for h in (3, 7, 14, 30)]
    young = 1.0 if age <= 4 else 0.0
    l_level = log1p(level)
    first = cw[0]
    recent_max = max(cw[-3:]) if n >= 3 else last
    fav10 = fav * 10
    sess10 = sess / 10
    m14 = margins[2]
    x = [l_level, slope * 5, s7 * 5, (s7 - slope) * 5, ep_age / 10,
         lg(level) - log1p(head3), log1p(visits) / 5] + margins + [
         fav10, sess10, fav * sess / 10, eff * fav * 50, eff * sess / 2,
         young, young * l_level, young * fav10, young * sess10,
         log1p(age), resid_sd, log1p(level * 30) - ln_need, log1p(head3),
         log1p(first), log1p(recent_max), fav10 ** 2 / 5, fav * l_level * 5,
         eff * l_level, log1p(visits) - l_level, young * log1p(first),
         young * fav10 ** 2 / 5, eff * ep_age / 2, l_level * fav10,
         m14 * resid_sd * 2, s3 * 5, log1p(med3) - log1p(median(cw)),
         (s3 - slope) * 5]
    x += [slope_m(10) * 5,
          (eff - bisect_root(lambda mi: project(mi, 14) - need, -0.2, 1.0)) * 5,
          m14 * (1.0 if age >= 8 else 0.3), 1.0]
    return x, age


def drift(gs):
    # Log ratio of second-half to first-half daily visits, pooled.
    if not gs:
        return 0.0
    a = b = 0
    for g in gs:
        dv = g["daily_visits"]
        h = max(1, len(dv) // 2)
        a += sum(dv[:h])
        b += sum(dv[h:])
    return lg((b + 1) / (a + 1))


def expected_points(ps, post):
    # Expected pass points for naming k = 0..10 picks, where ps[i] is
    # the breakout probability of the i-th ranked game and post is the
    # week-type posterior.  For each k we grow the joint distribution of
    # (hits so far, discounted gain so far) over the first k picks and
    # combine it with the hit-count distribution of the remaining games.
    # A week's score clears bar b when gain >= b * DCUM[max(k, min(t,10))];
    # each bar is worth 2 points per nonzero week type (5 for an empty
    # list in a zero week).  Class-conditional pass rates are blended
    # 50/50 with the unconditional rate, which hedges the week-type
    # posterior instead of trusting it outright.
    n = len(ps)
    suf = [[1.0]]
    for p in reversed(ps):
        q = suf[-1]
        suf.append([(q[t] * (1 - p) if t < len(q) else 0.0)
                    + (q[t - 1] * p if t else 0.0)
                    for t in range(len(q) + 1)])
    suf.reverse()
    # Which week types can produce a given total hit count t.
    cls = [[c for c, (lo, hi) in enumerate(((0, 10 ** 9), (2, 4), (4, 8),
                                            (11, 18))) if lo <= t <= hi]
           for t in range(n + 11)]
    res = [0.0] * 11
    state = {(0, 0): 1.0}
    for k in range(11):
        if k > n:
            res[k] = -1e18
        else:
            rest = suf[k]
            denom = [DCUM[max(k, min(t, 10))] * 200
                     for t in range(k + len(rest))]
            pmass = [[0.0] * 3 for _ in range(4)]
            mass = [0.0] * 4
            for (h, gain), pr in state.items():
                if pr < 1e-15:
                    continue
                for r, prr in enumerate(rest):
                    t = h + r
                    if prr < 1e-15 or t == 0:
                        continue
                    wgt = pr * prr
                    for c in cls[t]:
                        mass[c] += wgt
                        for b, bar in enumerate((0.2, 0.4, 0.6)):
                            pmass[c][b] += wgt * (gain >= bar * denom[t])
            uncond = [pmass[0][b] / mass[0] if mass[0] > 1e-12 else 0.0
                      for b in range(3)]
            res[k] = post[0] * 5.0 * (k == 0) + sum(
                post[c] * 2.0 * sum(
                    0.5 * (pmass[c][b] / mass[c] if mass[c] > 1e-12 else 0.0)
                    + 0.5 * uncond[b] for b in range(3))
                for c in (1, 2, 3) if post[c] >= 1e-9)
        if k < n and k < 10:
            p = ps[k]
            g = GAIN[k]
            nxt = {}
            for (h, gain), pr in state.items():
                nxt[(h, gain)] = nxt.get((h, gain), 0) + pr * (1 - p)
                nxt[(h + 1, gain + g)] = nxt.get((h + 1, gain + g), 0) + pr * p
            state = nxt
    return res


def solve(snap):
    games = snap["games"]
    elig = [g for g in games if (g.get("visits") or 0) < 25e3]
    big = [g for g in games if (g.get("visits") or 0) >= 25e3]
    d_big = drift(big)
    d_elig = drift(elig)
    X = []
    ages = []
    ids = []
    for g in elig:
        x, age = game_feats(g)
        X.append(x)
        ages.append(age)
        ids.append(g["id"])
    n = len(X)
    margins = []
    p_full = []
    p_marg = []
    p_pair = []
    p_young = []
    for i, x in enumerate(X):
        age = ages[i]
        visits = ex(x[6] * 5) - 1
        m = dot(RW, x) - lg(10 ** 5 - visits)
        if age <= 7:
            young_m = dot(WRY, [x[j] for j in YRI] + [1.0]) - lg(10 ** 5 - visits)
            m = 0.45 * m + 0.55 * young_m
        margins.append(m)
        yg = 1.0 if age <= 4 else 0.0
        lv = [m, m * yg, m * (1 - yg)] + [x[j] for j in SUB] + [1.0]
        p_full.append(sigmoid(dot(lv, WF)))
        p_marg.append(sigmoid(WM[0] * m + WM[1] * m * yg + WM[2]))
        p_pair.append(sigmoid(dot(lv, WP)))
        if age <= 7:
            p_young.append(sigmoid(dot([m] + [x[j] for j in YI] + [1.0], WY)))
        else:
            p_young.append(0.0)
    # Week posterior: zero-week logistic head on standardised week
    # features, times Gaussian class centres for quiet/normal/viral.
    em = sorted([m for m, a in zip(margins, ages) if a >= 8], reverse=True)
    pf_sorted = sorted(p_full, reverse=True)
    sm = sorted(margins)
    wf = [sum(em[:4]), sum(p_full), sum(pf_sorted[:5]), d_big * 10,
          d_elig * 10, sum(sm[-5:])]
    zraw = (d_big * 10, wf[2], wf[5], sum(em[:10]) / 10,
            sm[len(sm) // 2] if sm else 0.0)
    z = [(a - m) / s for a, m, s in zip(zraw, MU, SD)]
    p_zero = sigmoid(dot(z + [1.0], WZ))
    ll = [-.5 * sum((CE[c][j] - (wf[j] - KM[j]) / KS[j]) ** 2 / KV[j]
                    for j in range(6)) for c in range(3)]
    top = max(v / 2.5 for v in ll)
    exv = [ex(v / 2.5 - top) for v in ll]
    sp = sum(exv)
    post = [p_zero] + [(1 - p_zero) * exv[c] / sp for c in range(3)]
    post = [0.65 * post[c] + 0.35 * p for c, p in enumerate(PRIOR)]
    if d_big > 0 and post[0] > 0.25:
        # Every practice zero week had negative big-game drift; a rising
        # week is not a zero week, so cap that posterior mass.
        post = [0.25] + [p * 0.75 / sum(post[1:]) for p in post[1:]]
    # Ranking score: viral weeks trust the full head, quiet weeks the
    # margin head; young games blend in the young head either way.
    mix = []
    marg_young = []
    for i in range(n):
        mm = 0.7 * ((1 - post[3]) * p_marg[i] + post[3] * p_full[i]) \
            + 0.3 * p_pair[i]
        if ages[i] <= 7:
            mm = 0.5 * mm + 0.5 * p_young[i]
            marg_young.append(0.5 * p_marg[i] + 0.5 * p_young[i])
        else:
            marg_young.append(p_marg[i])
        mix.append(mm)
    rank_score = marg_young if (post[1] >= post[2] and post[1] >= post[3]) else mix
    order = sorted(range(n), key=lambda i: -rank_score[i])
    # Sharpen the mixed probabilities by a posterior-weighted gamma, then
    # let the DP choose the pick count.
    gamma = post[0] + post[1] * 1.3 + post[2] * 1.6 + post[3]
    ps = []
    for i in order:
        mm = min(max(mix[i], 1e-6), 1 - 1e-6)
        ps.append(sigmoid(gamma * lg(mm / (1 - mm))))
    exp_pts = expected_points(ps, post)
    k = max(range(11), key=lambda i: exp_pts[i])
    if k == 3 and ps[2] >= 0.246:
        # Quiet-week guard: at t=2 a 0.6 pass needs both hits ranked
        # 1-2, so when the DP hedges to k=3 while the third pick still
        # looks strong, naming only two protects the top tier.
        k = 2
    return [ids[i] for i in order[:k]]


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or \
        ("/input" if os.path.isdir("/input") else "input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or \
        ("/output" if in_dir == "/input" else "output")
    os.makedirs(out_dir, exist_ok=True)
    for fn in sorted(os.listdir(in_dir)):
        if fn.endswith(".in"):
            with open(os.path.join(in_dir, fn)) as f:
                snap = json.load(f)
            with open(os.path.join(out_dir, fn[:-3] + ".out"), "w") as f:
                json.dump({"ranked": solve(snap)}, f)


if __name__ == "__main__":
    main()
