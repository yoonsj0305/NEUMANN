"""Used world h4 only: do words work? first pass, answers and machines kept, second pass, and a check that a word can be taken off a table"""
from lang import *; import time
W_,M,Z=open_world("h4"); X=questions(W_.seed); ex=Exact(); forget(); t=time.process_time(); B=Bench2(X); print("bench",round(time.process_time()-t,1)); A={}
for z in Z[:int(sys.argv[1])]:
    f=solve(B,W_,z["n"],ex)
    if f: A[z["n"]]=f; print(z["n"],f["how"],right(W_,M,z,f),f["p"])
for n,f in A.items(): p=name(f); made(Word(p)) if len(names(p))>1 else None
print({k:(type(r).__name__,getattr(r,"p",None)) for k,r in MADE.items()}); t=time.process_time(); B=Bench2(X); print("bench with words",round(time.process_time()-t,1),B.nshelf)
w=next(k for k,r in MADE.items() if isinstance(r,Word)); y=[G.safe((w,("rev","x")),x,[]) for x in X]; B.start([vid(v) for v in y]); a,k,_,_=B.kids(B.root); i=13+int(w[1:]); print("a word can be taken off:",i in a.tolist(),"| python and C agree",all(vid(MADE[w](x))==L_ for x,L_ in zip(X,run_ids((w,"x"),[vid(x) for x in X]))))
for z in Z[:int(sys.argv[1])]:
    if z["n"] not in A: f=solve(B,W_,z["n"],ex); print(z["n"],f and (f["how"],right(W_,M,z,f),f["p"]))
