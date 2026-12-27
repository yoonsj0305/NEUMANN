"""Why did GROWTH_DESIGN say +1.9 bits (laws of moving systems) and gate 0 about 0? The OLD coder (ceiling.py, unchanged), the same laws; only WHICH later laws are averaged and WHAT is drawn again for the interval change.
python3 why_differ.py   (inside this folder)"""
import sys,os; HERE=H=os.path.dirname(os.path.abspath(__file__)); G=H+"/../.."; sys.argv=["x"]; src=open(G+"/ceiling.py").read(); __file__=G+"/ceiling.py"; exec(src[:src.rindex('if __name__=="__main__"')])
_cuts=cuts
def cuts(t,k): return _cuts(t,k) if k<3 else [(f,n if sum(isinstance(x,str) and x not in(HOLE,"#") for x in subs(f))>=2 else 0) for f,n in _cuts(t,k)]     # content.py: a kept part must name at least two products
import importlib.util; sp_=importlib.util.spec_from_file_location("r0",HERE+"/recount0.py"); r0=importlib.util.module_from_spec(sp_); sp_.loader.exec_module(r0)
def terms(t):
    o=[]
    def go(x):
        if isinstance(x,str): o.append(x)
        else: [go(z) for z in x[1:]]
    go(t); w=max([1]+[1+max(["sabcdefg".index(c) for c in x if c!="#"]+[0]) for x in o]); return tuple(sorted({tuple(0 if x=="#" else x.count(c) for c in "sabcdefg"[:w]) for x in o}))
def job(a):
    U,seed,chance=a; r=random.Random(f"w{seed}{chance}"); I=list(range(len(U))); random.Random(seed).shuffle(I); al=[t for u in U for t in u]; ar={}
    for t in al:
        for x in subs(t): ar[x if isinstance(x,str) else x[0]]=0 if isinstance(x,str) else len(x)-1
    voc=sorted(ar)
    if chance: b=Model(voc); b.count(al); b.count(al); U=[[z for z in(draw(voc,ar,b,nop(t),r) for t in u) if z] for u in U]
    past=[]; rest=[]
    for i in I:
        if len(past)<160: past+=U[i][:160-len(past)]
        else: rest+=[(i,t) for t in U[i]]
    P=set(past); K={terms(t) for t in past}; F=fit(voc,past,False); M=fit(voc,past,True); o=[]
    for i,t in rest:
        if t in P or not nop(t): continue
        x=terms(t); o.append((i,F.cost(t)[0]-M.cost(t)[0],len(x)>=3 and all(r0.dist(x,k)>1 for k in K)))
    return chance,o
if __name__=="__main__":
    U=corpora()["dynamics"]
    with Pool(2) as p: Z=p.map(job,[(U,s,c) for s in range(16) for c in(False,True)],1)
    for nm,f in(("every later law that is not identical (as in GROWTH_DESIGN)",lambda z:True),("contract: 3 terms or more and more than one term away",lambda z:z[2]),("the rest: short, or one term away",lambda z:not z[2])):
        S=[[z[1] for z in o if f(z)] for c,o in Z if not c]; C=[z[1] for c,o in Z if c for z in o if f(z)]; b=sum(C)/max(1,len(C)); A=collections.defaultdict(list)
        for c,o in Z:
            if not c:
                for z in o:
                    if f(z): A[z[0]].append(z[1])
        x=[sum(v)/len(v)-b for v in S if v]; y=[sum(v)/len(v)-b for v in A.values()]; c1,c2=ci(x),ci(y); print(f"{nm}: laws a split {sum(map(len,S))/len(S):.0f} | splits drawn again {c1[0]:+.2f} [{c1[1]:+.2f}, {c1[2]:+.2f}] | systems ({len(y)}) drawn again {c2[0]:+.2f} [{c2[1]:+.2f}, {c2[2]:+.2f}]",flush=True)
    import resource; print("CPU",round(sum(resource.getrusage(k).ru_utime for k in(resource.RUSAGE_SELF,resource.RUSAGE_CHILDREN))),"s")
