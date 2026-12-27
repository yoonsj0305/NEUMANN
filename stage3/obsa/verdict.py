"""OBS-A verdict, fixed before the problems were drawn. verdict.py <all.txt> <run folder>"""
import sys,json,numpy as np; from score import *
A,D=sys.argv[1:3]; Y=problems(A,D+"/ids"); rd=lambda f:{int(k):v for k,v in json.load(open(D+"/"+f)).items()}; R=rd("s1.json"); Q=rd("s4.json"); I=sorted(R); J=sorted(Q); n=len(I); K=4
def ci(x,B=10000): x=np.array(x,float); g=np.random.default_rng(0); m=np.sort(x[g.integers(0,len(x),(B,len(x)))].mean(1)*100); return "%+.2f%%p [%+.2f, %+.2f]"%(100*x.mean(),m[int(.025*B)],m[int(.975*B)]),m[int(.025*B)]
F={i:fixed(R[i],Y[i]) for i in I}; P={i:asking(R[i],Y[i],K) for i in I}; N={i:asking(R[i],Y[i],K,False) for i in I}; r=lambda d:sum(v==1 for v in d.values()); w=lambda d:sum(v==-1 for v in d.values()); g=lambda d:{i:v[0] for i,v in d.items()}
PG,NG=g(P),g(N); cF=sum(R[i]["cpu"] for i in I); cP=sum(v[3] for v in P.values()); asked=sum(v[1] for v in P.values()); print("problems",n)
print("16 terms, 1 s, evidence rule: right",r(F),"wrong",w(F),"silent",sum(v==2 for v in F.values()),"no law",sum(v==0 for v in F.values()),"cpu %.0f"%cF,"| without the rule right",sum(fixed(R[i],Y[i],False)==1 for i in I),"wrong",sum(fixed(R[i],Y[i],False)==-1 for i in I))
print("asking up to 4, 1 s: right",r(PG),"wrong",w(PG),"cpu %.0f"%cP,"terms asked",asked,"| the same without searching again: right",r(NG),"wrong",w(NG))
a,lo=ci([(PG[i]==1)-(F[i]==1) for i in I]); O1=2*w(PG)<=w(F) and lo>0; print("O1 asking repairs the answers: wrong",w(F),"->",w(PG),"(at most half), right",a,"(lower end > 0) =>",O1)
rf=[i for i in I if P[i][2]>0]; h=sum(P[i][0]==1 for i in rf); O2=len(rf)>0 and h/len(rf)>=.10; print("O2 asking leads to new laws: of",len(rf),"problems with a refuted law",h,"end right = %.1f%% (needs >= 10%%) =>"%(100*h/max(1,len(rf))),O2)
z=lambda q,k:asking(q,Y[k],K)[0]==1
c1,_=ci([z(R[i],i) for i in J]); c4,_=ci([z(Q[i],i) for i in J]); a4,l4=ci([z(Q[i],i)-z(R[i],i) for i in J]); f1=sum(R[i]["cpu"] for i in J); f4=sum(asking(Q[i],Y[i],K)[3] for i in J); O3=l4>0; print("O3 four times the search on",len(J),"problems, both asking: right",c1,"->",c4,"| difference",a4,"(lower end > 0) => ",O3,"| cpu %.0f -> %.0f"%(f1,f4),"wrong",sum(asking(R[i],Y[i],K)[0]==-1 for i in J),"->",sum(asking(Q[i],Y[i],K)[0]==-1 for i in J))
b=[(fixed(R[i],Y[i])==1,z(R[i],i),fixed(Q[i],Y[i])==1,z(Q[i],i)) for i in J]; print("the first",len(J),": right with nothing more %d | only by asking %d | only by searching longer %d | only by both %d | by neither %d"%(sum(x[0] for x in b),sum(not x[0] and x[1] for x in b),sum(not x[0] and not x[1] and x[2] for x in b),sum(not any(x[:3]) and x[3] for x in b),sum(not any(x) for x in b)))
for nm,c,o,k,q in (("fixed",cF,0,r(F),w(F)),("asking",cP,asked,r(PG),w(PG))): print(nm,"CPU s per right answer %.2f, terms asked per right answer %.2f"%(c/k,o/k))
e=(cF/r(F)-cP/r(PG))/(asked/r(PG)); print("price of one asked term at which both cost the same per right answer: %.3f CPU s"%e)
L={}
for h in("rand","chosen"):
    x=[json.loads(l) for p in(0,1) for l in open(f"{D}/{h}.{p}")]; assert len(x)==20; L[h]=sum(d["ok"] is True for d in x); print("lists,",h,"16 more observations: solved",L[h],"of 20, wrong",sum(d["ok"] is False for d in x),"cpu %.0f"%sum(d["cpu"] for d in x))
O4=max(L.values())>=3; print("O4 observations open unsolved lists (>= 3 of 20) =>",O4); y=lambda v:"YES" if v else "NO"
print("VERDICT a problem should be a source that can be asked (O1):",y(O1),"| asking also forms structure that search alone does not find (O2 or O4):",y(O2 or O4))
