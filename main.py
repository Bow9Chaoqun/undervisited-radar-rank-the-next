import base64,json,math,os,struct
lg=math.log
ex=math.exp
GAIN=[200,126,100,86,77,71,67,63,60,58]
DCUM=[0,1.0,1.63093,2.13093,2.561606,2.948459,3.304666,3.638,3.953465,4.254495,4.543559]
SUB=[11,12,0,16,17,18,19,4,5,22,24,30,35,36,37,39,40]
YI=[0,24,11,12,13,35,4,6,22,25]
YRI=[0,1,2,35,24,25,11,12,13,4,6,22,9,36]
PRIOR=(2/17,6/17,3/17,6/17)
V=[v/2000 for v in struct.unpack('<166h',base64.b85decode('p#gsWng1FA_W;HMW&qy-vH?8;Bma^Ah5&5;D*!V9NdcSyApx@i$o@e4#sWbAhW-HnTmLrzX8>9N^!^h7_XchN$^J+GL;A@8rT?k^WB&qEQUpo=N&iU!wfh|cOahhx-v99YAN}kDrU0b?Uq(m?5d${{0tIRUzW&|+VgZW(^8UB|vIPkKRsUN5J^!2jkN-3Pwf~d;M-B@9)&2nmNddV7H3T68QU3V<<^V(h{QesLa09IU3I6Z@!2e?ZJpW4oIR5|ucM1&x;`==VqX9hsO8{W{Rr=QeYXQpyFZBZYjr#QczWN;Lt_6<}==X{Ha^?#QR|n<_lLD#%i~Sih1QW9f2{+06BnUki+Xli3QW4q-DEp@QfcaGZcljgxO8b5Ni~W4}o&fv%nF%EdP73J<P6#Rq;R0*{4*_BXr30h`'))]
RW,WRY,WF,WM,WP,WY,WZ,MU,SD,KM,KS,CE,KV=V[:42],V[42:57],V[57:78],V[78:81],V[81:102],V[102:114],V[114:120],V[120:125],V[125:130],V[130:136],V[136:142],V[142:160],V[160:]
CE=[CE[:6],CE[6:12],CE[12:]]
def sg(z):return 1/(1+ex(-max(-30.,min(30.,z))))
def dt(u,v):return sum(a*b for a,b in zip(u,v))
def md(a):
 s=sorted(a);n=len(s)
 return s[n//2] if n%2 else .5*(s[n//2-1]+s[n//2])
def cs(w):
 w=list(w)
 for _ in range(2):
  for i in range(len(w)):
   nb=w[max(0,i-2):i]+w[i+1:i+3]
   if nb and w[i]>3.5*md(nb)+25:w[i]=md(nb)
 return w
def fe(w):
 n=len(w);y=[lg(v+1) for v in w]
 sy=[0.0];sxy=[0.0]
 for i,v in enumerate(y):
  sy.append(sy[-1]+v);sxy.append(sxy[-1]+i*v)
 best=None
 for s in range(n):
  if s>=2:
   m0=md(y[:s]);err=sum(min((v-m0)**2,1) for v in y[:s])
  else:err=0
  if n-s>=2:
   m=n-s;sx=(s+n-1)*m/2
   dn=m*((n*(n-1)*(2*n-1)-s*(s-1)*(2*s-1))/6)-sx*sx
   b1=(m*(sxy[n]-sxy[s])-sx*(sy[n]-sy[s]))/dn if dn>0 else 0
   b0=((sy[n]-sy[s])-b1*sx)/m
   err+=sum(min((y[i]-b0-b1*i)**2,1) for i in range(s,n))
  else:b0,b1=y[-1],0
  pen=err+(0.15 if s else 0)
  if best is None or pen<best[0]:best=(pen,s,b0,b1)
 _,s,b0,b1=best
 return max(ex(b0+b1*(n-1))-1,0),b1,s
def br(f,lo,hi,it=30):
 flo=f(lo)
 for _ in range(it):
  mi=(lo+hi)/2
  if flo*f(mi)<=0:hi=mi
  else:lo=mi;flo=f(mi)
 return (lo+hi)/2
def gf(g):
 d=g.get("daily_visits") or [0]
 age=max(int(g.get("days_since_release") or len(d)),1)
 w=d[-min(age,14):] if age<14 else list(d)
 n=len(w);cw=cs(w);sw=sum(cw);last=cw[-1]
 if n>=3:level,slope,split=fe(cw)
 elif n==2:level,slope,split=last,lg((last+1)/(cw[0]+1)),0
 else:level,slope,split=last,0.0,0
 med3=md(cw[-3:]) if n>=3 else last
 level=min(max(level,.4*med3),2.5*med3+5) if med3>0 else max(level,0.0)
 ep_age=float(n-1-split)
 visits=g.get("visits") or 0
 if split==0 and slope>.03 and age>=14:
  gap_now=level*age-visits
  def resid(mi):
   l0=level*ex(-slope*mi)
   return l0*max(age-mi,0)+(level-l0)/slope-visits
  if gap_now*((level-level*ex(-slope*age))/slope-visits)<0:ep_age=br(resid,0.0,float(age),25)
  else:ep_age=14.0
 s7=fe(cw[-7:])[1] if n>=7 else slope
 y=[lg(vv+1) for vv in cw]
 if n>=3:
  my=sum(y)/n;mx=(n-1)/2
  dn=sum((i-mx)**2 for i in range(n))
  b1=sum((i-mx)*(y[i]-my) for i in range(n))/dn if dn>0 else 0.0
  resid_sd=math.sqrt(max(sum(vv*vv for vv in y)/n-my*my-b1*b1*dn/n,0.0))
  s3=(y[-1]-y[-3])/2
 else:resid_sd=.3;s3=slope
 fav=(g.get("favorites") or 0)/max(visits,1.0)
 sess=g.get("avg_session_min") or 0
 head3=md(cw[:3]) if n>=3 else cw[0]
 eff=slope*sw/(sw+60)
 need=10**5-visits;ln_need=lg(need)
 def project(gg,horizon):
  if abs(gg)<1e-9:return level*30
  return level*((ex(gg*(horizon+1))-ex(gg))/(ex(gg)-1)+(30-horizon)*ex(gg*horizon))
 margins=[lg(project(eff,h)+1)-ln_need for h in (3,7,14,30)]
 young=1.0 if age<=4 else 0.0
 l_level=lg(level+1);first=cw[0]
 recent_max=max(cw[-3:]) if n>=3 else last
 fav10=fav*10;sess10=sess/10;m14=margins[2]
 x=[l_level,slope*5,s7*5,(s7-slope)*5,ep_age/10,lg(level)-lg(head3+1),lg(visits+1)/5]+margins+[fav10,sess10,fav*sess/10,eff*fav*50,eff*sess/2,young,young*l_level,young*fav10,young*sess10,lg(age+1),resid_sd,lg(level*30+1)-ln_need,lg(head3+1),lg(first+1),lg(recent_max+1),fav10**2/5,fav*l_level*5,eff*l_level,lg(visits+1)-l_level,young*lg(first+1),young*fav10**2/5,eff*ep_age/2,l_level*fav10,m14*resid_sd*2,s3*5,lg(med3+1)-lg(md(cw)+1),(s3-slope)*5]
 x+=[(fe(cw[-10:])[1] if n>=10 else slope)*5,(eff-br(lambda mi:project(mi,14)-need,-0.2,1.0))*5,m14*(1.0 if age>=8 else 0.3),1.0]
 return x,age
def dr(gs):
 if not gs:return 0.0
 a=b=0
 for g in gs:
  dv=g["daily_visits"];h=max(1,len(dv)//2)
  a+=sum(dv[:h]);b+=sum(dv[h:])
 return lg((b+1)/(a+1))
def ep(ps,post):
 n=len(ps);suf=[[1.0]]
 for p in reversed(ps):
  q=suf[-1]
  suf.append([(q[t]*(1-p) if t<len(q) else 0.0)+(q[t-1]*p if t else 0.0) for t in range(len(q)+1)])
 suf.reverse()
 cls=[[c for c,(lo,hi) in enumerate(((0,10**9),(2,4),(4,8),(11,18))) if lo<=t<=hi] for t in range(n+11)]
 res=[0.0]*11;state={(0,0):1.0}
 for k in range(11):
  if k>n:res[k]=-1e18
  else:
   rest=suf[k]
   denom=[DCUM[max(k,min(t,10))]*200 for t in range(k+len(rest))]
   pmass=[[0.0]*3 for _ in range(4)];mass=[0.0]*4
   for (h,gain),pr in state.items():
    if pr<1e-15:continue
    for r,prr in enumerate(rest):
     t=h+r
     if prr<1e-15 or t==0:continue
     wgt=pr*prr
     for c in cls[t]:
      mass[c]+=wgt
      for b,bar in enumerate((0.2,0.4,0.6)):pmass[c][b]+=wgt*(gain>=bar*denom[t])
   uncond=[pmass[0][b]/mass[0] if mass[0]>1e-12 else 0.0 for b in range(3)]
   res[k]=post[0]*5.0*(k==0)+sum(post[c]*2.0*sum(0.5*(pmass[c][b]/mass[c] if mass[c]>1e-12 else 0.0)+0.5*uncond[b] for b in range(3)) for c in (1,2,3) if post[c]>=1e-9)
  if k<n and k<10:
   p=ps[k];g=GAIN[k];nxt={}
   for (h,gain),pr in state.items():
    nxt[(h,gain)]=nxt.get((h,gain),0)+pr*(1-p)
    nxt[(h+1,gain+g)]=nxt.get((h+1,gain+g),0)+pr*p
   state=nxt
 return res
def solve(snap):
 games=snap["games"]
 elig=[g for g in games if (g.get("visits") or 0)<25e3]
 big=[g for g in games if (g.get("visits") or 0)>=25e3]
 d_big=dr(big);d_elig=dr(elig)
 X=[];ages=[];ids=[]
 for g in elig:
  x,age=gf(g);X.append(x);ages.append(age);ids.append(g["id"])
 n=len(X);margins=[];p_full=[];p_marg=[];p_pair=[];p_young=[]
 for i,x in enumerate(X):
  age=ages[i];visits=ex(x[6]*5)-1
  m=dt(RW,x)-lg(10**5-visits)
  if age<=7:
   young_m=dt(WRY,[x[j] for j in YRI]+[1.0])-lg(10**5-visits)
   m=0.45*m+0.55*young_m
  margins.append(m)
  yg=1.0 if age<=4 else 0.0
  lv=[m,m*yg,m*(1-yg)]+[x[j] for j in SUB]+[1.0]
  p_full.append(sg(dt(lv,WF)))
  p_marg.append(sg(WM[0]*m+WM[1]*m*yg+WM[2]))
  p_pair.append(sg(dt(lv,WP)))
  p_young.append(sg(dt([m]+[x[j] for j in YI]+[1.0],WY)) if age<=7 else 0.0)
 em=sorted([m for m,a in zip(margins,ages) if a>=8],reverse=True)
 pf_sorted=sorted(p_full,reverse=True);sm=sorted(margins)
 wf=[sum(em[:4]),sum(p_full),sum(pf_sorted[:5]),d_big*10,d_elig*10,sum(sm[-5:])]
 zraw=(d_big*10,wf[2],wf[5],sum(em[:10])/10,sm[len(sm)//2] if sm else 0.0)
 z=[(a-m)/s for a,m,s in zip(zraw,MU,SD)]
 p_zero=sg(dt(z+[1.0],WZ))
 ll=[-.5*sum((CE[c][j]-(wf[j]-KM[j])/KS[j])**2/KV[j] for j in range(6)) for c in range(3)]
 top=max(v/2.5 for v in ll);exv=[ex(v/2.5-top) for v in ll];sp=sum(exv)
 post=[p_zero]+[(1-p_zero)*exv[c]/sp for c in range(3)]
 post=[0.65*post[c]+0.35*p for c,p in enumerate(PRIOR)]
 if d_big>0 and post[0]>0.25:post=[0.25]+[p*0.75/sum(post[1:]) for p in post[1:]]
 mix=[];marg_young=[]
 for i in range(n):
  mm=0.7*((1-post[3])*p_marg[i]+post[3]*p_full[i])+0.3*p_pair[i]
  if ages[i]<=7:mm=0.5*mm+0.5*p_young[i];marg_young.append(0.5*p_marg[i]+0.5*p_young[i])
  else:marg_young.append(p_marg[i])
  mix.append(mm)
 rank_score=marg_young if (post[1]>=post[2] and post[1]>=post[3]) else mix
 order=sorted(range(n),key=lambda i:-rank_score[i])
 gamma=post[0]+post[1]*1.3+post[2]*1.6+post[3]
 ps=[]
 for i in order:
  mm=min(max(mix[i],1e-6),1-1e-6)
  ps.append(sg(gamma*lg(mm/(1-mm))))
 exp_pts=ep(ps,post)
 k=max(range(11),key=lambda i:exp_pts[i])
 if k==3 and ps[2]>=0.246:k=2
 return [ids[i] for i in order[:k]]
def main():
 i=os.environ.get("MAKEFUN_INPUT_DIR") or ("/input" if os.path.isdir("/input") else "input")
 o=os.environ.get("MAKEFUN_OUTPUT_DIR") or ("/output" if i=="/input" else "output")
 os.makedirs(o,exist_ok=True)
 for fn in sorted(os.listdir(i)):
  if fn.endswith(".in"):
   with open(os.path.join(i,fn)) as f:s=json.load(f)
   with open(os.path.join(o,fn[:-3]+".out"),"w") as f:json.dump({"ranked":solve(s)},f)
if __name__=="__main__":main()
