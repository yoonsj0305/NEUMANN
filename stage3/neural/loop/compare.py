"""One arm on one used world, from where the frozen base stopped.  python3 compare.py <arm> <world> <cpu> <out folder>
arms: K the base alone goes on (its own search, larger each time, and the answers to the same questions as a further check) | S shelf and outsides only: no new problems, no steps | P nothing learned | L | N1 N2 N3 | two letters: groups of the first, steps of the second
endings: -g no groups, -m new laws are not kept, -f nothing learned from solved laws, -s groups but no steps"""
from arms import *; import resource
name,w,T,out=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]),sys.argv[4]; base,*no=name.split("-"); W_=five(w); os.makedirs(out,exist_ok=True)
def alone(W_,T):
    t0=time.process_time(); X=[t for n in range(6) for t in __import__("itertools").product(range(4),repeat=n)]; r=random.Random(f"questions:{W_.seed}"); ask=list(range(85))+r.sample(range(85,len(X)),43); A=[[(X[x],W_.ask(i,X[x])) for x in ask] for i in range(W_.n)]; nodes=0; found=[]; b=960000; pool=300000; inv0=G.Inverses(); left=lambda:T-(time.process_time()-t0)
    def take(i,p,how):
        if all(G.safe(p,x,W_.inv)==y for x,y in A[i] if y is not None): W_.solved[i]=p; found.append(dict(problem=i,how=how,at=round(time.process_time()-t0,1),prog=repr(p))); return keep(W_,p)
    while left()>0 and len(W_.solved)<W_.n:
        voc=list(UN)+[("I",k) for k in range(len(W_.inv))]; cs={o:2 for o in voc+BI}; un=[i for i in range(W_.n) if i not in W_.solved]; m,_,n=G.bidir_stage(W_.tasks,un,voc,W_.inv,inv0,pool,cs); nodes+=n; new=[take(i,p,"backward") for i,p,_ in m]; b*=2
        for i in un:
            if i in W_.solved or left()<=0: continue
            p,n=G.solve(W_.tasks[i],voc,W_.inv,int(min(b,2000000,left()*60000)),cs); nodes+=n; p is not None and take(i,p,"forward")
        b=min(b,1000000)
    return found,dict(cpu=round(time.process_time()-t0,1),nodes=nodes)
if base=="K": found,stat=alone(W_,T)
else:
    A=Plain() if base=="S" else arm(base); s=Loop(W_,A,T,M=500000,memory="m" not in no,group="g" not in no and base!="S",skeleton=base!="S",feedback=base not in"SP" and "f" not in no)
    if s.feedback: A.learn(W_)                                                                                            # inside the limit: the clock already runs
    s.run(); found,stat=s.found,s.stat
stat["memory MB"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024
json.dump(dict(arm=name,world=w,limit=T,start=sorted(W_.start),solved={str(i):repr(p) for i,p in W_.solved.items()},inv=[repr(p) for p in W_.inv],found=found,stat=stat),open(f"{out}/{name}_w{w}.json","w"),default=int); print(name,w,"solved",len(W_.start),"->",len(W_.solved),[(f["problem"],f["how"],f["at"]) for f in found],stat,flush=True)
