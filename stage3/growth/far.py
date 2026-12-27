"""After ceiling.py. Is the gain in dynamics a principle carried to independent systems, or variants of one system? Later laws are kept only if they come from a system that is far from every earlier one.
near(A,B): one of A's lines with 3 or more terms equals one of B's, or differs from it by a single term. python3 far.py > far.txt"""
import sys; sys.argv=["x"]; exec(open("ceiling.py").read().split('if __name__=="__main__"')[0])
def terms(t): return frozenset() if t is None else (terms(t[1])|terms(t[2]) if not isinstance(t,str) and t[0]=="add" else frozenset([t]))
def near(a,b): return any(len(x)>=3 and len(x^y)<=(0 if len(x)<3 else 1) for x in map(terms,a) for y in map(terms,b))
def run(job):
    U0,n,seed,chance,far=job; r=random.Random(f"far{n}{seed}{chance}"); U=list(U0); r.shuffle(U); ar={}
    for u in U:
        for t in u:
            for x in subs(t): ar[x if isinstance(x,str) else x[0]]=0 if isinstance(x,str) else len(x)-1
    voc=sorted(ar)
    if chance: full=Model(voc); al=[t for u in U for t in u]; full.count(al); full.count(al); U=[[z for z in(draw(voc,ar,full,nop(t),r) for t in u) if z] for u in U]
    past=[]; P=[]; k=0
    while k<len(U) and len(past)<n: past+=U[k]; P.append(U[k]); k+=1
    rest=U[k:]; keep=[u for u in rest if not far or not any(near(u,p) for p in P)]; S0=set(past); new=[t for u in keep for t in u if t not in S0]
    if len(new)<4: return None
    F=fit(voc,past,False); G=fit(voc,past,True); return n,chance,seed,far,sum(F.cost(t)[0]-G.cost(t)[0] for t in new)/len(new),len(keep)/max(1,len(rest)),len(new)
if __name__=="__main__":
    D=corpora()["dynamics"]; m=len(D); g=list(range(m))
    def f(i):
        while g[i]!=i: i=g[i]
        return i
    for i in range(m):
        for j in range(i): 
            if near(D[i],D[j]): g[f(i)]=f(j)
    c=collections.Counter(f(i) for i in range(m)); print("systems",m,"| families of near systems: sizes",sorted(c.values(),reverse=True)[:12],"| systems with no near one",sum(v==1 for v in c.values()))
    with Pool(2) as p: Z=[z for z in p.imap_unordered(run,[(D,n,s,ch,fa) for n in(20,80,160) for s in range(40) for ch in(False,True) for fa in(False,True)],4) if z]
    for n in(20,80,160):
        for fa in(False,True):
            a={z[2]:z for z in Z if z[0]==n and z[3]==fa and not z[1]}; b={z[2]:z for z in Z if z[0]==n and z[3]==fa and z[1]}; w=sorted(set(a)&set(b)); d=[a[i][4]-b[i][4] for i in w]
            if w: x=ci(d); print(f"n={n:3d} {'only far systems' if fa else 'all later systems'}: principles beyond chance {x[0]:+.2f} bits [{x[1]:+.2f}, {x[2]:+.2f}] | real {sum(a[i][4] for i in w)/len(w):+.2f} chance {sum(b[i][4] for i in w)/len(w):+.2f} | later systems kept {100*sum(a[i][5] for i in w)/len(w):.0f}%, new laws {sum(a[i][6] for i in w)/len(w):.0f}, splits {len(w)}")
    G=fit(sorted({y for u in D for t in u for x in subs(t) for y in [x if isinstance(x,str) else x[0]]}),[t for u in D for t in u],True); print("parts kept from all systems:",[repr(x) for x in G.lib])
