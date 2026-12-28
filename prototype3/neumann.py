"""NEUMANN, prototype 3. One phenomenon, seen under several conditions or over time, with parts that were not measured.

  python3 neumann.py table.csv [seconds] [condition column] [--time] [--input column] [--know file.json] [--improve]
     last column = what is to be explained; rows with the same value in the condition column were seen under the same condition

one table, one condition    -> prototype 2 is used unchanged (../prototype2)
several conditions          -> conditions.py: what is common to all of them, what differs, whether what differs can be said by the condition
--time (first column)       -> also system.py: holders and links, including holders that were never measured. what predicts hidden and later rows better is kept
--input column              -> what was done to the system from outside
--know file.json            -> what other phenomena taught is tried first; what is learned here is added
--improve                   -> design.py: a change of structure that should make what is seen follow the input, tried on the system as found and on every reading that did as well
"""
import sys,os,json,argparse,numpy as np; H=os.path.dirname(os.path.abspath(__file__))
def one(X,y,names,sec,seed,log):
    """prototype 2 in a process of its own (it has modules of the same names)"""
    import subprocess,tempfile; f=tempfile.mktemp(".csv"); np.savetxt(f,np.c_[X,y],delimiter=",",header=",".join(names+["answer"]),comments=""); r=subprocess.run([sys.executable,"-W","ignore",H+"/../prototype2/neumann.py",f,str(sec)],capture_output=True,text=True); os.remove(f); log(r.stdout.strip()); return r.stdout
def solve(X,y,names=None,c=None,sec=120.,seed=0,log=print,desc=None,dnames=(),time_=False,u=None,dose=None,know=None,table="table"):
    """-> dict(kind, law / system, text, hidden, beyond)"""
    X=np.asarray(X,float); y=np.asarray(y,float); names=list(names or [f"x{j}" for j in range(X.shape[1])])
    if (c is None or len(np.unique(c))<2) and not time_: return dict(kind="one",text=one(X,y,names,sec,seed,log))
    from knowledge import Knowledge; K=Knowledge(know) if know else None; c=np.zeros(len(y),int) if c is None else np.asarray(c); o=np.lexsort((X[:,0],np.unique(c,return_inverse=True)[1])); lab,c=np.unique(c[o],return_inverse=True); X,y=X[o],y[o]; u=None if u is None else np.asarray(u,float)[o]; dose=None if dose is None else np.asarray(dose,float)[o]; G=len(lab); R=[]
    if u is None:
        from conditions import discover; U=None if desc is None else np.asarray(desc,float)[o][np.searchsorted(c,np.arange(G))]
        l=discover(dict(X=X,y=y,c=c,G=G,x=names,yn="answer",U=U,desc=list(dnames)),sec=sec*(.5 if time_ else 1),seed=seed,log=log,known=K); R.append(dict(kind="law",law=l,text=l.text,hidden=l.hidden,beyond=l.beyond))
        if K is not None: K.learn(l,table)
    if time_:
        import system as S; m=S.discover(c,c,X[:,0],y,u=u,dose=dose,sec=sec*(.5 if u is None else 1),seed=seed,act=True,laws=("const","lin","diff","sat","prod")+(("input","gate") if u is not None else ()),log=log,seeds=K.systems() if K else ()); R.append(dict(kind="system",law=m,text=m.text,hidden=m.hidden,beyond=m.beyond))
        if K is not None: K.learn_system(m,table)
    if K is not None: K.save()
    R.sort(key=lambda r:r["hidden"]*(r["beyond"] or r["hidden"])); R[0]["other"]=R[1:]; return R[0]
def better(m,y,u,sec=30.,log=print,seed=0):
    """parts to attach so that what is seen follows what is asked. m: a system found with an input"""
    import design as D; w=D.World(seed=seed); P=[]
    for s in [m.s]+m.alt[:4]: P.append((D.plant_of(s),1.,1/m.ts,D.level(D.plant_of(s),w,1.,1/m.ts)))
    e0,_=D.score(P[0][0],[D.BASE],w,P[0][1]*P[0][3],P[0][2]); a,_,_=D.improve(P,w,sec/2,False,seed); b,arc,n=D.improve(P,w,sec/2,True,seed); return dict(asis=float(e0[0]),tuned=(a[1],a[2],a[3].text()),changed=(b[1],b[2],b[3].text()),readings=len(P))
if __name__=="__main__":
    q=argparse.ArgumentParser(); q.add_argument("table"); q.add_argument("sec",nargs="?",type=float,default=120.); q.add_argument("by",nargs="?",default=None); q.add_argument("--time",action="store_true"); q.add_argument("--input"); q.add_argument("--dose"); q.add_argument("--know"); q.add_argument("--improve",action="store_true"); a=q.parse_args()
    t=np.genfromtxt(a.table,delimiter=",",names=True); N=list(t.dtype.names); xs=[n for n in N[:-1] if n not in(a.by,a.input,a.dose)]; y=t[N[-1]]
    r=solve(np.stack([t[n] for n in xs],1),y,xs,None if a.by is None else t[a.by],sec=a.sec,desc=None if a.by is None else t[a.by][:,None],dnames=[a.by] if a.by else [],time_=a.time,u=t[a.input] if a.input else None,dose=t[a.dose] if a.dose else None,know=a.know,table=os.path.basename(a.table))
    if r["kind"]!="one":
        for z in [r]+r["other"]:
            l=z["law"]; print(f"\n[{z['kind']}{'' if z is r else ', did less well'}]  hidden rows {z['hidden']:.4f}, beyond the range {z['beyond'] if z['beyond'] is None else round(z['beyond'],4)}, survives {l.holds:.0%} of the parts, {len(l.alt)} other readings do as well\n  {N[-1]} = {l.sy:.5g} * [ {l.text} ]" if z["kind"]=="law" else f"\n[system{'' if z is r else ', did less well'}]  hidden rows {z['hidden']:.4f}, beyond what was seen {z['beyond']:.4f}, survives {l.holds:.0%} of the parts, {len(l.alt)} other readings do as well\n  {l.text}")
            if z["kind"]=="law" and l.k: print(f"  numbers that differ between conditions: {l.k} (the network needed {l.codes})"+("" if not l.explained else f"\n  what differs, said by the condition: {l.explained['text']}" if max(l.explained["err"])<.5 else "\n  what is known of the conditions does not say what differs"))
        if a.improve and a.input and r["kind"]=="system": b=better(r["law"],y,t[a.input]); print(f"\nto make what is seen follow what is asked: as it is, error {b['asis']:.3f}; best by tuning {b['tuned'][0]:.3f} (used {b['tuned'][1]:.2f}): {b['tuned'][2]}\n  best by a change of structure {b['changed'][0]:.3f} (used {b['changed'][1]:.2f}): {b['changed'][2]}   (worst and mean of {b['readings']} readings)")
