"""Can the engine say laws for which nobody gave a word, and is a law found once cheaper the next time? Events are those the eye found by itself (no law used). First 40 s to learn, last 20 s to test."""
import sys,json,collections; sys.path[:0]=["/home/claude/neumann/stage3/whole"]; from whole import *; import made; sys.path.append(HW+"/../joint"); from eye import by_eye,Plain
from principle import fit,say
import beats as B; one.HUMAN=False; S=[]
for s in range(100,114):
    x,E,Lw=made.scene(s,60); Sc=B.Beats(B.together(x)); st,i=whole(Sc,by_eye(Plain()),.6)
    for c in st.C:
        if c.n<40: continue
        d=[max(float(B.match(Sc.t[c.kind>=0]+o,e)) for o in(-.06,-.04,-.02,0,.02,.04,.06)) for e in E]
        if max(d)<.9: continue
        o=[Sc.t[z.kind==0] for z in st.C if z is not c]; a,b=c.kind.copy(),c.kind; a[Sc.t>=40]=-1; S.append((s,Life(Sc.t,a,1,[q[q<40] for q in o]),Life(Sc.t,b,1,o),Lw[int(np.argmax(d))]))
print("causes",len(S)); T=Tongue(sys.argv[1]); R=collections.defaultdict(list); best={}
def test(L,j,P_): return dens(L.w[j],P_[:,0],P_[:,1]).mean()
def one_(a,b,known=None):
    J=[j for j in range(5,len(b.w)) if b.t[j+1]>40]; ja=list(range(5,len(a.w))); n0=numbers(np.zeros(len(ja)),a.w[ja]); base=told(np.zeros(len(J)),b.w[J],n0).mean(); t=time.process_time(); F=form(T,[a],0,only=known); l=lawof(T,a,0,F); t=time.process_time()-t; return J,ja,base,(test(b,J,np.array([l.say(b,j) for j in J]))-base if l else 0.),t,l
for s,a,b,Lw in S:
    J,ja,base,g,t,l=one_(a,b); R["engine, all programs"].append(g); R["cpu all"].append(t); best[s]=best.get(s,[])+([l.parts[0][1][0]] if l else [])
    X=lambda L,j:np.array([[L.w[i],*[L.w[i-n] for n in range(1,6)]] for i in j]); A_,B_=X(a,ja),X(b,J)
    for nm,u in(("people: last",(1,)),("line through the last five",(1,2,3,4,5))): c,sd=fit(A_,u); R[nm].append(dens(b.w[J],say(B_,u,c),sd).mean()-base)
    M=lambda Z:np.c_[Z[:,0],np.median(Z[:,1:],1)]; c,sd=fit(M(A_),(1,)); R["people: lately"].append(dens(b.w[J],say(M(B_),(1,),c),sd).mean()-base)
    cut=cuts(a.w,"gaps"); q=lambda L:np.searchsorted(cut,L.w)
    for n in(1,2):                                                                                    # a table of the last one or two signs
        v=lambda L,j:np.array([sum(int(q(L)[i-k-1])*4**k for k in range(n)) for i in j]); R[f"table of the last {n}"].append(told(v(b,J),b.w[J],numbers(v(a,ja),a.w[ja])).mean()-base)
    law_=[]; P_=[int(np.argmin(np.abs(np.exp(b.w[j])-0))) for j in J[:1]]
for s,a,b,Lw in S:                                                                                    # programs that did best in the other scenes only
    C=collections.Counter(g for k,v in best.items() if k!=s for g in v); K=np.array([g for g,_ in C.most_common(8)]); _,_,_,g,t,_=one_(a,b,K); R["engine, eight programs from other scenes"].append(g); R["cpu eight"].append(t)
r=np.random.default_rng(0)
for s,a,b,Lw in S: _,_,_,g,t,_=one_(a,b,r.choice(400,8,replace=False)); R["engine, eight short programs by chance"].append(g)
for k,v in R.items(): print(f"{k:42} {np.mean(v):+.3f}"+("" if k[:3]=="cpu" else f" bits a wait; more than .05 in {sum(z>.05 for z in v)}/{len(v)}, less than -.05 in {sum(z<-.05 for z in v)}"))
for n in(1,2): z=[k for k,q in enumerate(S) if q[3][0]==n]; print("planted laws that look",n,"back:",len(z),{k:round(float(np.mean([v[i] for i in z])),2) for k,v in R.items() if k[:3]!="cpu"})
print(C.most_common(5),[str(T.prog(g)) for g,_ in C.most_common(5)])
