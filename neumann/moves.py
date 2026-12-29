"""python3 moves.py : which ways of rebuilding came out of it? Every chain that ended well is cut down to what it needed and described in words every whole shares: put in, taken out, made stronger or weaker,
how strongly its acts feel each other, and whether the first act alone would have broken what is asked"""
import sys,json,collections; from invent import *; import bench
word=lambda j,o:"put in" if o==0 else "taken out" if j==0 else "stronger" if j>o else "weaker"
def watch(D,T,rng,sec):
    t=time.process_time(); cur=D; O=[]
    while time.process_time()-t<sec:
        acts,d=chain(cur,None if rng.random()<.3 else T[rng.integers(len(T))],rng)
        if d is None: continue
        q,_=needed(cur,acts); X=Draft(D.W,d.z)
        if not X.ok or X.breach>1e-6 or X.price>=cur.price-1e-12: continue
        a=cur.cp(); a.do(q[0][0],q[0][1]); C=np.abs(cur.m[0].C).max(0); feel=[float(C[x[0],y[0]]/np.sqrt(abs(C[x[0],x[0]]*C[y[0],y[0]])+1e-300)) for x,y in zip(q[:-1],q[1:])]; o=np.abs(C)/np.sqrt(np.abs(np.outer(np.diag(C),np.diag(C)))+1e-300); O.append(dict(way=" + ".join(sorted(word(j,z) for e,j,z in q)),n=len(q),broke=bool(a.breach>1e-6),feel=float(np.mean(feel)) if feel else None,usual=float(np.median(o[~np.eye(len(o),dtype=bool)])),gain=1-X.price/cur.price)); cur=X
    return O,cur
if __name__=="__main__":
    T=[Taste.load(f"{H}/run/taste_{k}_1.npz") for k in("frame","net")]; R={}; r=np.random.default_rng(777); fr=[begin(small_frame(r)) for _ in range(20)]; nt=[begin(small_net(r,1.852)) for _ in range(20)]
    for name,Ds,sec in(("small frames",fr,1.5),("small nets",nt,1.5),("Hanoi",[begin(hanoi()) for _ in range(3)],10),("power 33",[(lambda W:Draft(W,W.z0))(grid("case33bw")) for _ in range(3)],2),("New York",[begin(newyork()) for _ in range(3)],8)):
        O=[]; 
        for i,D in enumerate(Ds):
            if D is not None: O+=watch(D,T,np.random.default_rng(i),sec)[0]
        c=collections.Counter(o["way"] for o in O if o["n"]>1); m=[o for o in O if o["n"]>1]; R[name]=dict(single=sum(o["n"]==1 for o in O),several=len(m),broke_first=float(np.mean([o["broke"] for o in m])) if m else None,feel=float(np.median([o["feel"] for o in m])) if m else None,usual=float(np.median([o["usual"] for o in m])) if m else None,ways=c.most_common(6)); print(name,R[name],flush=True)
    json.dump(R,open(f"{H}/run/moves.json","w"),default=float)
