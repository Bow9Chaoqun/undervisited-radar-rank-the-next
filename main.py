import json,math,os
lg=math.log;ex=math.exp
sg=lambda z:1/(1+ex(-z))if z>=0 else ex(z)/(1+ex(z))
def md(a):
 a=sorted(a);n=len(a);return a[n//2]if n%2 else(a[n//2-1]+a[n//2])/2
def fe(w):
 n=len(w);y=[lg(v+1)for v in w];sy=[0.];sxy=[0.];q=n*(n-1)*(2*n-1)
 for i,v in enumerate(y):sy.append(sy[-1]+v);sxy.append(sxy[-1]+i*v)
 bs=None
 for s in range(n):
  e=sum(min((v-md(y[:s]))**2,1)for v in y[:s])if s>=2 else 0
  if n-s>=2:
   m=n-s;sx=(s+n-1)*m/2;dn=m*((q-s*(s-1)*(2*s-1))/6)-sx*sx
   b1=(m*(sxy[n]-sxy[s])-sx*(sy[n]-sy[s]))/dn if dn>0 else 0;b0=((sy[n]-sy[s])-b1*sx)/m
   e+=sum(min((y[i]-b0-b1*i)**2,1)for i in range(s,n))
  else:b0,b1=y[-1],0
  p=e+(.15 if s else 0)
  if bs is None or p<bs[0]:bs=(p,s,b0,b1)
 _,s,b0,b1=bs;return max(ex(b0+b1*(n-1))-1,0),b1,s
def br(f,lo,hi):
 fl=f(lo)
 for _ in range(25):
  mi=(lo+hi)/2
  if fl*f(mi)<=0:hi=mi
  else:lo=mi;fl=f(mi)
 return(lo+hi)/2
def gf(g):
 d=g.get("daily_visits")or[0];age=max(int(g.get("days_since_release")or len(d)),1)
 w=d[-min(age,14):]if age<14 else list(d);n=len(w);cw=list(w)
 for _ in range(2):
  for i in range(n):
   nb=cw[max(0,i-2):i]+cw[i+1:i+3]
   if nb and cw[i]>3.5*md(nb)+25:cw[i]=md(nb)
 sw=sum(cw);last=cw[-1]
 if n>=3:level,slope,split=fe(cw)
 elif n==2:level,slope,split=last,lg((last+1)/(cw[0]+1)),0
 else:level,slope,split=last,0.,0
 med3=md(cw[-3:])if n>=3 else last
 level=min(max(level,.4*med3),2.5*med3+5)if med3>0 else max(level,0.)
 ep=float(n-1-split);visits=g.get("visits")or 0
 if split==0 and slope>.03 and age>=14:
  def rs(mi):
   l0=level*ex(-slope*mi);return l0*max(age-mi,0)+(level-l0)/slope-visits
  ep=br(rs,0.,float(age))if(level*age-visits)*((level-level*ex(-slope*age))/slope-visits)<0 else 14.
 s7=fe(cw[-7:])[1]if n>=7 else slope
 y=[lg(v+1)for v in cw]
 if n>=3:
  my=sum(y)/n;mx=(n-1)/2;dn=sum((i-mx)**2 for i in range(n))
  b1=sum((i-mx)*(y[i]-my)for i in range(n))/dn if dn>0 else 0.
  rsd=math.sqrt(max(sum(v*v for v in y)/n-my*my-b1*b1*dn/n,0.));s3=(y[-1]-y[-3])/2
 else:rsd=.3;s3=slope
 fav=(g.get("favorites")or 0)/max(visits,1.);sess=g.get("avg_session_min")or 0
 head3=md(cw[:3])if n>=3 else cw[0];eff=slope*sw/(sw+60);need=10**5-visits;ln=lg(need)
 def pj(gg,h):
  return level*30 if abs(gg)<1e-9 else level*((ex(gg*(h+1))-ex(gg))/(ex(gg)-1)+(30-h)*ex(gg*h))
 ms=[lg(pj(eff,h)+1)-ln for h in(3,7,14,30)]
 yg=1.0 if age<=4 else 0.;ll=lg(level+1);first=cw[0];rmax=max(cw[-3:])if n>=3 else last
 f10=fav*10;s10=sess/10;m14=ms[2];gap=(eff-br(lambda gg:pj(gg,14)-need,-.2,1.))*5
 x=[ll,slope*5,s7*5,(s7-slope)*5,ep/10,lg(level)-lg(head3+1),lg(visits+1)/5]+ms+[f10,s10,fav*sess/10,eff*fav*50,eff*sess/2,yg,yg*ll,yg*f10,lg(age+1),rsd,lg(level*30+1)-ln,lg(head3+1),lg(first+1),lg(rmax+1),f10**2/5,eff*ll,lg(visits+1)-ll,eff*ep/2,m14*rsd*2,s3*5,lg(med3+1)-lg(md(cw)+1),(s3-slope)*5,m14*(1.0 if age>=8 else .3),yg*s10,fav*ll*5,yg*lg(first+1),yg*f10**2/5,ll*f10,gap,1.]
 return x,age
BLOB="420,-409,-135,274,246,712,102,475,428,574,-221,-107,134,-149,44,54,327,155,290,-310,-1217,714,65,-376,7,-166,100,89,1785,-311,-198,-1473,211,-155,434,55,-267,20,109,-356,21157,1372,-219,-219,408,497,69,609,403,-30,-783,-834,-394,275,402,10656,2361,765,1596,413,427,-21,-73,531,-433,478,-523,798,-814,-326,-299,-337,-224,0,-76,4417,3652,-529,-302,1142,289,853,347,528,-233,-9,383,-144,530,-416,624,-851,-551,-220,-191,-92,0,-48,0,2746,476,173,839,368,-179,146,-1216,-1400,-669,37,96,-2815,-1393,-1233,-568,-1402,-5769,1454,4285,-2066,-1146,-6542,2827,1912,2765,659,424,-637,13078,4920,2483,14089,-1099,2073,6234,1785,2498,4434,2528,-1232,-1628,-1630,-428,-1673,-1270,-1218,-628,-657,-2180,158,-971,2455,2590,2611,2025,2126,2341,740,373,338,1122,933,935"
_w=[int(v)/2000 for v in BLOB.split(",")]
RW=_w[:41];WRY=_w[41:56];WF=_w[56:76];WM=_w[76:79];WP=_w[79:99];WY=_w[99:111];WZ=_w[111:117];MU=_w[117:122];SD=_w[122:127];KM=_w[127:133];KS=_w[133:139];CE=[_w[139+i*6:145+i*6]for i in range(3)];KV=_w[157:163]
SUB=[11,12,0,16,17,18,35,4,5,22,24,30,36,37,40,33];YI=[0,24,11,12,13,30,4,6,22,25];YRI=[0,1,2,30,24,25,11,12,13,4,6,22,9,31]
G=[200,126,100,86,77,71,67,63,60,58];DC=[0.];PR=[2/17,6/17,3/17,6/17]
for i in range(10):DC.append(DC[-1]+1/math.log2(i+2))
def dt(a,b):return sum(x*y for x,y in zip(a,b))
def dr(gs):
 if not gs:return 0.
 a=b=0
 for g in gs:
  dv=g.get("daily_visits")or[0];h=max(1,len(dv)//2);a+=sum(dv[:h]);b+=sum(dv[h:])
 return lg((b+1)/(a+1))
def ep(ps,post):
 n=len(ps);suf=[[1.]]
 for p in reversed(ps):
  q=suf[-1];suf.append([(q[t]*(1-p)if t<len(q)else 0)+(q[t-1]*p if t else 0)for t in range(len(q)+1)])
 suf.reverse()
 cls=[[c for c,(lo,hi)in enumerate(((0,10**9),(2,4),(4,8),(11,18)))if lo<=t<=hi]for t in range(n+11)]
 res=[0.]*11;st={(0,0):1.}
 for k in range(11):
  if k>n:res[k]=-1e18
  else:
   rd=suf[k];pm=[[0.]*3 for _ in range(4)];ms=[0.]*4;B=(.2,.4,.6)
   for(h,gk),pr in st.items():
    if pr<1e-15:continue
    for r,prr in enumerate(rd):
     if prr<1e-15:continue
     t=h+r
     if t==0:continue
     w=pr*prr;dn=DC[max(k,min(t,10))]*200
     for c in cls[t]:
      ms[c]+=w
      for bb in range(3):pm[c][bb]+=w*(gk>=B[bb]*dn)
   pu=[pm[0][bb]/ms[0]if ms[0]>1e-12 else 0 for bb in range(3)]
   res[k]=post[0]*5*(k==0)+sum(post[c]*2*sum(.7*(pm[c][bb]/ms[c]if ms[c]>1e-12 else 0)+.3*pu[bb]for bb in range(3))for c in(1,2,3)if post[c]>=1e-9)
  if k<n and k<10:
   p=ps[k];g=G[k];ns={}
   for(h,gk),pr in st.items():
    ns[h,gk]=ns.get((h,gk),0)+pr*(1-p);ns[h+1,gk+g]=ns.get((h+1,gk+g),0)+pr*p
   st=ns
 return res
def solve(snap):
 el=[];big=[]
 for g in snap["games"]:(el if(g.get("visits")or 0)<25000 else big).append(g)
 drift=dr(big);ed=dr(el)
 mr=[];pf=[];pm=[];pp=[];py=[];ids=[];ages=[]
 for g in el:
  x,age=gf(g);v=g.get("visits")or 0;ages.append(age);ids.append(g["id"])
  m=dt(RW,x)-lg(100000-v)
  if age<=7:m=.45*m+.55*(dt(WRY,[x[j]for j in YRI]+[1.])-lg(100000-v))
  mr.append(m);yg=1.0 if age<=4 else 0.
  lv=[m,m*yg,m*(1-yg)]+[x[j]for j in SUB]+[1.]
  pf.append(sg(dt(lv,WF)));pm.append(sg(WM[0]*m+WM[1]*m*yg+WM[2]));pp.append(sg(dt(lv,WP)))
  py.append(sg(dt([m]+[x[j]for j in YI]+[1.],WY))if age<=7 else 0.)
 em=sorted((mr[i]for i in range(len(mr))if ages[i]>=8),reverse=True);ps_=sorted(pf,reverse=True);sm=sorted(mr)
 wf=[sum(em[:4]),sum(pf),sum(ps_[:5]),drift*10,ed*10,sum(sm[-5:])]
 z5=[drift*10,wf[2],wf[5],sum(em[:10])/10,sm[len(sm)//2]if sm else 0.]
 z=[(z5[i]-MU[i])/SD[i]for i in range(5)];pz=sg(dt(z+[1.],WZ))
 ll=[-.5*sum((CE[c][j]-(wf[j]-KM[j])/KS[j])**2/KV[j]for j in range(6))for c in range(3)]
 mx=max(v/2.5 for v in ll);ev=[ex(v/2.5-mx)for v in ll];sp=sum(ev)
 post=[pz]+[(1-pz)*ev[c]/sp for c in range(3)]
 post=[.7*post[c]+.3*PR[c]for c in range(4)]
 if drift>0 and post[0]>.25:
  rest=sum(post[1:]);post=[.25]+[p*.75/rest for p in post[1:]]
 mix=[];pmy=[]
 for i in range(len(mr)):
  mm=.7*((1-post[3])*pm[i]+post[3]*pf[i])+.3*pp[i]
  if ages[i]<=7:mm=.33*mm+.67*py[i];pmy.append(.33*pm[i]+.67*py[i])
  else:pmy.append(pm[i])
  mix.append(mm)
 pu=pmy if(post[1]>=post[2]and post[1]>=post[3])else mix
 od=sorted(range(len(pu)),key=lambda i:-pu[i])
 gamma=post[0]+post[1]*1.3+post[2]*1.6+post[3]
 ps=[]
 for i in od:
  mm=min(max(mix[i],1e-6),1-1e-6);ps.append(sg(gamma*lg(mm/(1-mm))))
 E=ep(ps,post);k=max(range(11),key=lambda i:E[i])
 if k==3 and(ps[2]>=.246 or ps[2]<=.14):k=2
 return[ids[i]for i in od[:k]]
def main():
 e=os.environ.get;j=os.path.join
 i=e("MAKEFUN_INPUT_DIR")or("/input"if os.path.isdir("/input")else"input")
 o=e("MAKEFUN_OUTPUT_DIR")or("/output"if i=="/input"else"output")
 os.makedirs(o,exist_ok=True)
 for fn in sorted(os.listdir(i)):
  if fn.endswith(".in"):
   with open(j(i,fn))as f:s=json.load(f)
   with open(j(o,fn[:-3]+".out"),"w")as f:json.dump({"ranked":solve(s)},f)
if __name__=="__main__":main()
