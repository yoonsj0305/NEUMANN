"""One arm in one world.  python3 cell.py <D|S|X> <folder of worlds> <world> <cpu> <out> [beta mix]     D: the frozen loop | S: self-prediction | X: the same prices shuffled
The world is read once, before anything is made. The judge's file is opened only when the search is over."""
import sys,os,json; arm,fold,w,T,out=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4]),sys.argv[5]; extra=[float(a) for a in sys.argv[6:8]]
import selfd as SD; from selfd import *; import worlds as WO; from strike import Former as FE; from symb import Former as FS; WO.F=lambda n:f"{fold}/{n}.json"; assert not MADE; W_=WO.world(w); give(UN)
if arm=="D": s=Grow(W_,T,FS(),None,FE(),carry=Exact())
else: s=Self(W_,T,FS(),None,FE(),carry=Exact(),kind="self" if arm=="S" else "shuffled",**(dict(beta=extra[0],mix=extra[1]) if extra else {}))
s.run(); cpu=s.t(); J=json.load(open(f"{HS}/truth/{w}.json")); R={}
for n,p in W_.solved.items():
    bad=[]
    for k,(x,y) in enumerate(J[n]["ask"]):
        try: z=G.run(p,tuple(x),W_.inv)
        except Exception as e: z=None
        if z is None or list(z)!=y: bad.append(k)
    R[int(n)]=dict(right=not bad,bad=len(bad),first_bad=bad[:3],hidden=bool(J[n]["hidden"]),at=next(f["at"] for f in s.found if f["problem"]==n),prog=repr(p))
r=dict(arm=arm,world=w,limit=T,cpu=round(cpu,2),posed=W_.n,need=[n for n in range(W_.n) if J[n]["hidden"]],solved=R,laws=[repr(p) for p in W_.inv],made=[dict(m,parts=repr(m["parts"])) for m in s.made],stat=s.stat,price=None if arm=="D" else dict(cpu=round(s.tP,2),states=s.nP,spread=round(float(np.mean(s.spread)),3) if s.spread else 0,beta=s.beta,mix=s.mix))
json.dump(r,open(out,"w"),default=str); q=[n for n,v in R.items() if v["right"]]; print(arm,w,"right",len(q),"of",W_.n,"| needing a hidden operation",sum(R[n]["hidden"] for n in q),"of",len(r["need"]),"| wrong",len(R)-len(q),"| cpu",round(cpu,1),"| states",s.stat["states"],"formed on",s.stat["formed on"],"rounds",s.stat["rounds"],"| price",r["price"],"ended" ,"whole process",round(time.process_time(),1),flush=True)
