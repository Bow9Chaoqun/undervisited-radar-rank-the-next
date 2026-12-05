import json,math,os,struct,base64
lg=math.log;ex=math.exp
_N=struct.unpack("<166e",base64.b85decode("?kw@Lg|Ndig)E;rOE!wGFRE2C%%V0nK{e7jX|3ff%`~ksXt_Nzu&{G4#yF6|P&tt};jZVkzQ9ARVJww2cBEFbK|w7#VJM)rM@Wb<Ikc6r<}=wW4>)8wjx1>^ZZN%v|1~!?R5^^T<17a?b};9-Lo>#(5HF}WmBR2g*fp81@U)r0CarKR>obU~KC<6HAUbd;s<l2y6Fb8*A~_;EMK!Il^sRj~_^Dy8Ewi{hqOOiI9kUm>2R3cNTR)ez6SGRV!K~;sfJLi9H@u{@t3_NuqCe3+u{VH33PWZ%6*i_qH#`Y7A~obSel^}T<vVpe0W~}{YrLMk-@ItM5W1u>sG?uGo4bX!L$;H(g|?Ho;JTT($+=3otEIpyCNd_p5Vra^>NcaT=8Yph`8|I<Up{d@=P~;*Za#B9Ce7HmIik2Y"))
RW=[_N[0:39],_N[39:78]];WF=_N[78:96];WM=_N[96:99];KM=_N[99:108];KS=_N[108:117]
KV=_N[117:126];CE=[_N[126:135],_N[135:144],_N[144:153],_N[153:162]];DL=_N[162:166]
WT=[1/math.log2(i+1) for i in range(1,11)];WS=[0.0]
for w in WT:WS.append(WS[-1]+w)
def md(a):
 s=sorted(a);n=len(s);return s[n//2] if n%2 else .5*(s[n//2-1]+s[n//2])
def cl(w):
 w=list(w);n=len(w);sp=[0]*n
 for _ in range(2):
  for i in range(n):
   nb=[w[j] for j in range(max(0,i-2),min(n,i+3)) if j!=i]
   if nb:
    m=md(nb)
    if w[i]>3.5*m+25:sp[i]=1;w[i]=m
 return w,sp
def sf(w):
 n=len(w);y=[lg(v+1.0) for v in w];bs=None
 for s in range(n):
  e=sum(min((v-md(y[:s]))**2,1.0) for v in y[:s]) if s>=2 else 0.0
  if n-s>=2:
   xs=[float(i) for i in range(s,n)];ys=y[s:];m=len(xs)
   mx=sum(xs)/m;my=sum(ys)/m;dn=sum((x-mx)**2 for x in xs)
   b1=sum((x-mx)*(v-my) for x,v in zip(xs,ys))/dn if dn>0 else 0.0;b0=my-b1*mx
   e+=sum(min((y[i]-(b0+b1*i))**2,1.0) for i in range(s,n))
  else:b0,b1=y[-1],0.0
  p=e+(.15 if s>0 else 0)
  if bs is None or p<bs[0]:bs=(p,s,b0,b1)
 _,s,b0,b1=bs
 return max(ex(b0+b1*(n-1))-1.0,0.0),b1,s
def ft(g):
 d=g.get("daily_visits") or [0];age=max(int(g.get("days_since_release") or len(d)),1)
 w=d[-min(age,14):] if age<14 else list(d);n=len(w);cw,sp=cl(w)
 if n>=3:L,sl,s=sf(cw)
 elif n==2:L=cw[-1];sl=lg((cw[-1]+1)/(cw[0]+1));s=0
 else:L=cw[-1];sl=0.0;s=0
 l3=md(cw[-3:]) if n>=3 else cw[-1]
 L=min(max(L,.4*l3),2.5*l3+5) if l3>0 else max(L,0.0)
 A=float(n-1-s)
 if s==0 and sl>.03 and age>=14:
  v=g.get("visits") or 0
  def f(a):
   l0=L*ex(-sl*a);return l0*max(age-a,0)+(L-l0)/sl-v
  lo,hi=0.0,float(age)
  if f(lo)*f(hi)<0:
   for _ in range(40):
    mi=(lo+hi)/2
    if f(lo)*f(mi)<=0:hi=mi
    else:lo=mi
   A=(lo+hi)/2
  else:A=14.0
 s7=sf(cw[-7:])[1] if n>=7 else sl
 y=[lg(v+1.0) for v in cw]
 if n>=3:
  xs=[float(i) for i in range(n)];mx=sum(xs)/n;my=sum(y)/n
  dn=sum((x-mx)**2 for x in xs);b1=sum((x-mx)*(v-my) for x,v in zip(xs,y))/dn if dn>0 else 0.0
  b0=my-b1*mx;rs=math.sqrt(sum((y[i]-(b0+b1*i))**2 for i in range(n))/n)
 else:rs=.3
 dsp=14
 for i in range(n-1,-1,-1):
  if sp[i]:dsp=n-1-i;break
 fv=(g.get("favorites") or 0)/max(g.get("visits") or 0,1.0);se=g.get("avg_session_min") or 0
 f3=md(cw[:3]) if n>=3 else cw[0]
 e=sl*sum(cw)/(sum(cw)+60);v=g.get("visits") or 0;nd=100000-v
 def pj(D):return L*sum(ex(e*min(t,D)) for t in range(1,31))
 ms=[lg((pj(D)+1)/nd) for D in (3,7,14,30)]
 yg=1.0 if age<=4 else 0.0;lL=lg(L+1);L1=cw[0]
 Lm=max(cw[-3:]) if n>=3 else cw[-1]
 return [lL,sl*5,s7*5,(s7-sl)*5,A/10,lg(L/(f3+1)),lg(v+1)/5,ms[0],ms[1],ms[2],ms[3],
  fv*10,se/10,fv*se/10,e*fv*50,e*se/2,yg,yg*lL,yg*fv*10,yg*se/10,lg(age+1),lg(max(w)/(md(w)+1)),
  min(dsp,7)/7,rs,lg((L*30+1)/nd),lg(f3+1),lg(L1+1),lg(Lm+1),(fv*10)**2/5,(se/10)**2,
  fv*lL*5,e*lL,lg((v+1)/(L+1)),yg*lg(L1+1),yg*(fv*10)**2/5,e*A/2,lL*fv*10,ms[2]*rs*2,1.0],age
def sg(z):
 if z>=0:return 1/(1+ex(-z))
 e=ex(z);return e/(1+e)
def es(p):
 r=[]
 for k in range(11):
  dp=[0.0]*12;en=[0.0]*12;dp[0]=1.0
  for i,pi in enumerate(p):
   wi=WT[i] if i<k else 0.0
   nd=[v*(1-pi) for v in dp];ne=[v*(1-pi) for v in en]
   for t in range(11):
    nd[t+1]+=dp[t]*pi;ne[t+1]+=(en[t]+wi*dp[t])*pi
   nd[11]+=dp[11]*pi;ne[11]+=(en[11]+wi*dp[11])*pi
   dp,en=nd,ne
  r.append(sum(en[t]/WS[max(k,min(t,10))] for t in range(12) if WS[max(k,min(t,10))]>0))
 return r
def solve(gs):
 el=[g for g in gs if (g.get("visits") or 0)<25000]
 if not el:return []
 FA=[ft(g) for g in el];X=[f[0] for f in FA];AG=[f[1] for f in FA]
 mr=[];pf=[];pm=[]
 for i,g in enumerate(el):
  nd=100000-(g.get("visits") or 0)
  m=.5*(sum(a*b for a,b in zip(RW[0],X[i]))+sum(a*b for a,b in zip(RW[1],X[i])))-lg(nd)
  mr.append(m);yg=1.0 if AG[i]<=4 else 0.0
  lv=[m,m*yg,m*(1-yg)]+[X[i][j] for j in (11,12,0,16,17,18,19,4,5,24,26,33,21,22)]+[1.0]
  pf.append(sg(sum(a*b for a,b in zip(lv,WF))))
  pm.append(sg(WM[0]*m+WM[1]*m*yg+WM[2]))
 em=sorted((mr[i] for i in range(len(el)) if AG[i]>=8),reverse=True)
 ym=sorted((mr[i] for i in range(len(el)) if AG[i]<=4),reverse=True)
 ps=sorted(pf,reverse=True)
 wf=[sum(em[:4]),sum(em[:3]),em[0] if em else 0.0,sum(1 for v in em if v>-.6),
  sum(1 for v in em if v>-.3),sum(ym[:2]),ym[0] if ym else 0.0,sum(ps),sum(ps[:5])]
 z=[(wf[i]-KM[i])/KS[i] for i in range(9)]
 ll=[-.5*sum((CE[c][i]-z[i])**2/KV[i] for i in range(9)) for c in range(4)]
 mx=max(v/1.2 for v in ll);post=[ex(v/1.2-mx) for v in ll];sp=sum(post)
 post=[v/sp for v in post]
 pu=pf if post[3]>=.5 else pm
 od=sorted(range(len(el)),key=lambda i:-pu[i]);ids=[el[i]["id"] for i in od]
 E=[0.0]*11
 for c in range(4):
  bs=pf if c==3 else pm;pc=[]
  for i in od:
   p0=min(max(bs[i],1e-6),1-1e-6);pc.append(sg(lg(p0/(1-p0))+DL[c]))
  ec=es(pc)
  for k in range(11):E[k]+=post[c]*ec[k]
 k=max(range(11),key=lambda i:E[i])
 return ids[:k] if E[k]>=.08 else []
def main():
 idr="/input" if os.path.isdir("/input") else "input"
 odr="/output" if idr=="/input" else "output"
 os.makedirs(odr,exist_ok=True)
 for nm in sorted(os.listdir(idr)):
  if not nm.endswith(".in"):continue
  with open(os.path.join(idr,nm)) as fh:data=json.load(fh)
  gs=data["games"] if isinstance(data,dict) else data
  out=os.path.join(odr,nm[:-3]+".out")
  with open(out,"w") as fh:json.dump({"ranked":solve(gs)},fh)
  try:os.chmod(out,0o644)
  except OSError:pass
if __name__=="__main__":main()
