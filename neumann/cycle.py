"""python3 cycle.py n cap : a row of new problems of mixed kinds, larger than those played on. How much computing until a design within 2% of the best anybody found? Finding the law and learning from play are paid for in the same coin."""
import sys,json; from invent import *; from law import known
n,cap=int(sys.argv[1]),float(sys.argv[2]); r=np.random.default_rng(2024); mk=[mid_frame,lambda r:small_net(r,1.852,joints=16),mid_frame,lambda r:small_net(r,1.,joints=16)]; Ws=[]
while len(Ws)<n: D=begin(mk[len(Ws)%4](r)); Ws+=[D] if D is not None else []
TF,TN=[Taste.load(f"{H}/run/taste_{k}_1.npz") for k in("frame","net")]; pay=lambda k:json.load(open(f"{H}/run/taste_{k}_1.json"))["cpu"]; lawcost=known().cost
ways=dict(annealing=(lambda D,g:anneal(D,g,cap),0.),law=(lambda D,g:rebuild(D,None,g,cap,shake=60),lawcost),learned=(lambda D,g:rebuild(D,[TF,TN],g,cap,shake=60),lawcost+pay("frame")+pay("net")),by_hand=(lambda D,g:steep(D,g,cap),lawcost))
H_={w:[] for w in ways}; P={w:[] for w in ways}
for i,D in enumerate(Ws):
    o={w:f(D,np.random.default_rng(i)) for w,(f,_) in ways.items()}; b=min(x.price for x in o.values())
    for w,x in o.items(): t=[t for t,p in x.hist if p<=1.02*b]; H_[w].append(t[0] if t else cap); P[w].append(x.price/b)
    print(i,D.W.name,D.w.E,{w:(round(P[w][-1],3),round(H_[w][-1],1)) for w in ways},flush=True)
R=dict(cap=cap,pay={w:c for w,(_,c) in ways.items()},time=H_,price=P); json.dump(R,open(f"{H}/run/cycle.json","w"),default=float); A=np.cumsum(H_["annealing"])
for w,(_,c) in ways.items(): T=c+np.cumsum(H_[w]); e=np.flatnonzero(T<A); print(f"{w:10s} reached in {np.sum(np.array(P[w])<=1.02)} of {n}, price against best {np.exp(np.log(P[w]).mean()):.4f}, computing {np.sum(H_[w]):.0f} s + learning {c:.0f} s; cheaper than annealing from problem", int(e[0])+1 if len(e) else None,"on; the learning would be paid back after about",round(c/max(np.mean(H_["annealing"])-np.mean(H_[w]),1e-9)) if np.mean(H_["annealing"])>np.mean(H_[w]) else None,"problems")
