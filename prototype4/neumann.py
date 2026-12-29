"""NEUMANN, prototype 4.   python3 neumann.py table.csv [seconds] [condition column] [--time] [--input column] [--know file.json] [--improve]
     last column = what is to be explained; rows with the same value in the condition column were seen under the same condition

one table, one condition   -> prototype 2, unchanged
several conditions         -> principle.py: all conditions laid over each other as one curve; what differs; what every explanation agrees on; what is not decided and where to look next
--time (first column)      -> also holders and links that were never measured (system.py), and what all such systems agree on although they are built differently (behaviour.py)
--input / --improve        -> what was done to the system; a change of structure (design.py)
--know                     -> curves from other phenomena are laid on first; what is trusted here is added
networks of many parts     -> netlearn.py, redesign.py, hanoi.py (water), power.py (electricity)"""
import sys,os,argparse,numpy as np; H=os.path.dirname(os.path.abspath(__file__))
def one(X,y,names,sec):
    import subprocess,tempfile; f=tempfile.mktemp(".csv"); np.savetxt(f,np.c_[X,y],delimiter=",",header=",".join(names+["answer"]),comments=""); r=subprocess.run([sys.executable,"-W","ignore",H+"/../prototype2/neumann.py",f,str(sec)],capture_output=True,text=True,cwd=H+"/../prototype2"); os.remove(f); return r.stdout
if __name__=="__main__":
    q=argparse.ArgumentParser(); q.add_argument("table"); q.add_argument("sec",nargs="?",type=float,default=60.); q.add_argument("by",nargs="?"); q.add_argument("--time",action="store_true"); q.add_argument("--input"); q.add_argument("--dose"); q.add_argument("--know"); q.add_argument("--improve",action="store_true"); a=q.parse_args()
    t=np.genfromtxt(a.table,delimiter=",",names=True); N=list(t.dtype.names); xs=[n for n in N[:-1] if n not in(a.by,a.input,a.dose)]; X=np.stack([t[n] for n in xs],1); y=t[N[-1]]; c=np.zeros(len(y),int) if a.by is None else t[a.by]; lab,ci=np.unique(c,return_inverse=True)
    if len(lab)<2 and not a.time: print(one(X,y,xs,a.sec)); sys.exit()
    o=np.lexsort((X[:,0],ci)); X,y,ci=X[o],y[o],ci[o]; u=t[a.input][o] if a.input else None; dose=t[a.dose][o] if a.dose else None; K=None
    if a.know: from library import Library; K=Library(a.know)
    if u is None:
        from principle import *
        l=understand(dict(X=X,y=y,c=ci,G=len(lab),x=xs,yn=N[-1],U=lab[:,None] if len(lab)>=4 and a.by else None,desc=[a.by] if a.by else []),a.sec*(.5 if a.time else 1),known=K); tell(l)
        if l.explained and max(l.explained["err"])<.5: print(f"  what differs, said by {a.by}: {l.explained['text']}")
        if K: K.learn(l,os.path.basename(a.table))
    if a.time:
        import system as S,behaviour as B; m=S.discover(ci,ci,X[:,0],y,u=u,dose=dose,sec=a.sec*(.5 if u is None else 1),act=True,laws=("const","lin","diff","sat","prod")+(("input","gate") if u is not None else ()),seeds=K.seeds() if K else ()); held,op=B.of(m,0,u); print("  one system that explains it: "+m.text)
        print(f"  {1+len(m.alt)} systems explain it equally well, built in {held.get('different builds that explain it',(1,))[0]} ways. all of them behave so: "+("; ".join(f"{k} {v[0] if isinstance(v[0],(str,int)) else format(v[0],'.4g')}" for k,v in held.items() if k!="different builds that explain it") or "nothing in common could be confirmed")); print("  not decided: "+"; ".join(f"{k}: {v if isinstance(v,str) else '%.3g to %.3g'%v}" for k,v in op.items()))
        if K: K.learn_system(m,os.path.basename(a.table))
        if a.improve and u is not None:
            import design as D; w=D.World(); P=[(D.plant_of(s),1.,1/m.ts,D.level(D.plant_of(s),w,1.,1/m.ts)) for s in [m.s]+m.alt[:4]]; e0,_=D.score(P[0][0],[D.BASE],w,P[0][1]*P[0][3],P[0][2]); x,_,_=D.improve(P,w,8,False); z,_,_=D.improve(P,w,12,True); print(f"  to make what is seen follow what is asked: as it is, error {e0[0]:.3f}; best by tuning {x[1]:.3f}; best by a change of structure {z[1]:.3f} (used {z[2]:.2f}): {z[3].text()}")
    if K: K.save()
