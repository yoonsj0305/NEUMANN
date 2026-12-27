"""The three records where the hidden heart was not found: would it earn bits if it were given? (yardstick or search)"""
import sys; sys.path.insert(0,"/home/claude/neumann/stage3/joint/tried"); from s3 import *; import pickle
H_=pickle.load(open("/tmp/h10.pkl","rb"))
for rec in("a01","a11","a27"):
    x=signal(rec); b=beats(rec); A=Beats(x[:,:CUT]); r,C,_,_=H_[rec]; s=State(A,[c.copy() for c in C]); v=s.bits(); t=b[(b>.4)&(b<39.4)]; 
    for off in(0,-.02,.02): i=((t+off)*FS).astype(int); z=s.copy(); c=Cause(1,np.median(z.rest[:,i[:,None]+np.arange(-PRE,LEN-PRE)],1).astype(np.float32),[np.log(np.median(np.diff(t)))],[.08]); ok=z.born(c); print(rec,"beats",len(t),"offset",off,"adds",round(z.bits()-v) if ok else None,"match",match(A.t[z.C[-1].kind>=0],t) if ok else None,"size of the shape",round(float(np.abs(c.make).max()),2),flush=True)
