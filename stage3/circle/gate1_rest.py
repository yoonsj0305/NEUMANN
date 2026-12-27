"""Gate 1. The search without the answer, every judge, on the problems with one hidden call.  python3 gate1.py <weights> <out> <world> ..."""
from form import *; import pickle
W=pickle.load(open(sys.argv[1],"rb")); J=[(j,20) for j in [Order(),Short(),Size(),Follow(),Whole()]+[Learned(k,W[k]) for k in W]]+[(Short(),WIDE)]; ex=Exact(); big=Exact(1500000); R=[]
for w in sys.argv[3:]:
    W_,M,Z=open_world(w); B=Bench(questions(W_.seed))
    for z in Z:
        if len(z["calls"])!=1 or z["n"] not in (5,6,8,9): continue
        B.start([vid(W_.ask(z["n"],x)) for x in B.X]); E=evidence(W_,z["n"]); o=np.empty(64,np.int32)
        if any(all(y is None or G.safe(q,x,[])==y for x,y in E) for h in o[:L.onshelf(P(B.row0),P(o),64)].tolist() for q in [shelf_prog(h)]): print(w,z["n"],"already said",flush=True); continue
        r=dict(world=w,n=z["n"],op=z["calls"][0],around=len(names(z["flat"]))-1,arms={}); t,why=truth(B,z["flat"],M); r["written"]=why; h=M[z["calls"][0]]
        if t:
            st,i=t[2]; T=B.pairs(B.holes(st)[0],i); wr=(lambda out,below:lambda m:rebuild_(out,below,m))(*true_path(z["flat"],M)[:2]); C=ex([T])[0]; ok=[m for m in C if check(wr,m,E)]; r["depth"]=len(t[0])-1; r["given"]="right" if ok and one_answer(ok,wr) and strict(B,W_,M,z,wr,ok[0]) else "undecided" if ok else "more time" if any(check(wr,m,E) for m in big([T])[0]) else "none"
        for j,b in J:
            nm=j.name+(" wide" if b!=20 else ""); q,cpu=search(B,j,beam=b); at,kept=survive(B,q,t[0],t[1]) if t else (0,False); top=min((x_ for d in q for x_ in d["holes"]),key=lambda v:v[0],default=None); s,n,c2=settle(B,E,q,ex); a=dict(kept=kept,lost_at=at,cpu=round(cpu,2),making=round(c2,2),result="none",**n)
            if s: a.update(result="right" if strict(B,W_,M,z,s[2],s[1]) else "wrong",itself=same_far(s[1],h),size=s[1].size(),machine=dump(s[1])["machine"])
            if top: a["first refuted"]=not any(check(B.wrap(top[2],top[3]),m,E) for m in ex([B.pairs(B.holes(top[2])[0],top[4])])[0])
            if j.name=="short first" and b!=20: p=known(B,E,q); r["language suffices"]=bool(p) and strict_p(W_,M,z,p)
            r["arms"][nm]=a
        R.append(r); print(w,z["n"],why,r.get("depth"),r.get("given"),"suffices" if r["language suffices"] else "",{k:("K" if a["kept"] else ".")+a["result"][0]+("*" if a.get("itself") else "") for k,a in r["arms"].items()},flush=True)
        if L.nvals()>B.mark+3000000: L.reset(); L.trimv(B.mark); [Sp._c.pop(k) for k in [k for k,v in Sp._c.items() if v>=B.mark]]
json.dump(R,open(sys.argv[2],"w"),default=int)
