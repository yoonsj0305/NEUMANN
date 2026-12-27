"""COL-1 verdict, fixed before the problems were drawn. usage: verdict.py <all.txt> <struct out> <folder with k8 k6 k4 k2 k0 m2 .out>"""
import sys,random; from verdict0 import *; from sumup import load
Y=None; d=sys.argv[3]+"/"; M={k:load(d+k+".out") for k in ("k8","k6","k4","k2","k0","m2")}; Y=terms(sys.argv[1],set(M["k0"])); S=structural(sys.argv[2],Y); I=sorted(S); n=len(I); assert set(I)==set(M["k0"])
NC,FAR,ANY=3,4,2
def both(m,k):                                                       # memory answers first; where it says nothing the structural engine works as before
    o={}
    for i in I: r=int(m[i][k]); o[i]=r if r in (1,-1) else S[i][1]
    return o
def ci(a,b,B=10000):
    r=random.Random(0); D=[(a[i]==1)-(b[i]==1) for i in I]; c=(D.count(1),D.count(-1)); m=[]
    import numpy as np; g=np.random.default_rng(0); x=np.array(D); m=np.sort(x[g.integers(0,n,(B,n))].mean(1)*100); return 100*x.mean(),m[int(.025*B)],m[int(.975*B)]
f=lambda x:"%+.1f%%p [%+.1f, %+.1f]"%x; base={i:S[i][1] for i in I}; rt=lambda o:sum(v==1 for v in o.values()); wr=lambda o:sum(v==-1 for v in o.values())
A={k:both(M[k],NC) for k in M}; F=both(M["k0"],FAR)
print("problems",n,"| structure alone right",rt(base),"wrong",wr(base),"silent",sum(v==2 for v in base.values()),"| without the evidence rule",sum(s[0]==1 for s in S.values()),sum(s[0]==-1 for s in S.values()))
for k in M: m=M[k]; c=lambda a,v:sum(int(r[a])==v for r in m.values()); print(k,"memory alone right/wrong: any",c(ANY,1),c(ANY,-1),"| not a copy",c(NC,1),c(NC,-1),"| far",c(FAR,1),c(FAR,-1),"| with structure",rt(A[k]),wr(A[k]),"| ms per problem %.2f"%(1000*sum(float(r[5]) for r in m.values())/n))
k1=ci(A["k0"],base); K1=k1[0]>=5 and k1[1]>0; print("K1 observed columns help with real problems never seen:",f(k1),"(>= +5, lower end > 0) =>",K1)
k2=ci(F,base); K2=k2[0]>=3 and k2[1]>0; print("K2 columns more than 1,000 numbers away only:",f(k2),"(>= +3, lower end > 0) =>",K2)
m=M["k0"]; r=sum(int(x[NC])==1 for x in m.values()); w=sum(int(x[NC])==-1 for x in m.values()); K3=wr(A["k0"])<=wr(base)+.01*n and r/(r+w)>=.95; print("K3 safety: wrong answers",wr(base),"->",wr(A["k0"]),"; right answers lost",sum(base[i]==1 and A["k0"][i]!=1 for i in I),"; precision of the memory %.3f (needs >= .95) =>"%(r/(r+w)),K3)
g=[rt(A[k]) for k in ("k8","k6","k4","k2","k0")]; k4=ci(A["k0"],A["k2"]); K4=all(a<b for a,b in zip([rt(base)]+g,g)) and k4[1]>0; print("K4 growth: right with 0, 1/256, 1/64, 1/16, 1/4, all of the experience",rt(base),g,"last step",f(k4),"=>",K4)
cb=sum(S[i][2] for i in I); 
cost=lambda k:sum(float(M[k][i][5])+(0 if int(M[k][i][NC]) in (1,-1) else S[i][2]) for i in I)
print("CPU s for the problems: structure alone %.0f |"%cb," ".join("%s %.0f"%(k,cost(k)) for k in ("k8","k6","k4","k2","k0")),"| CPU s per right answer: %.2f ->"%(cb/rt(base))," ".join("%.2f"%(cost(k)/rt(A[k])) for k in ("k8","k6","k4","k2","k0")),"(building the store is written separately)")
print("two columns (record):",f(ci(A["m2"],A["k0"])),"at",round(sum(float(x[5]) for x in M["m2"].values())),"CPU s")
y=lambda b:"YES" if b else "NO"; print("VERDICT observed, not understood columns are knowledge that works outside (K1, K2, K3):",y(K1 and K2 and K3),"| and it grows with experience (K4):",y(K4))
