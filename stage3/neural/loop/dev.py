"""Worlds the system makes for itself, played as whole worlds (nothing solved beforehand), only to look for faults and to set the few numbers of the loop. Never one of the five."""
from arms import *; from selfworld import make,ev
def selfmade(k):
    X=[t for t in (PL.Learner(G.UNARY,G.BINARY,None,0,1,[],None)).X]; law,callers,ans=make(f"dev{k}",X); r=random.Random(f"dev tasks {k}")
    # the programs again, for longer inputs: the maker is deterministic, so ask it for the answers to the examples as well
    ex=[[tuple(r.randrange(4) for _ in range(r.randint(*z))) for _ in range(n)] for z,n in(((1,6),8),((8,14),20),((15,19),20),((20,30),20))]; flat=[x for e in ex for x in e]; _,_,a2=make(f"dev{k}",flat); ix={x:i for i,x in enumerate(X)}; T=[];F=[]
    for i in range(len(ans)):
        z=[]; p=0
        for e in ex: z.append([(x,y) for x,y in zip(e,a2[i][p:p+len(e)]) if y is not None]); p+=len(e)
        T.append(dict(train=z[0],test=z[1],valid=z[2])); F.append(z[3])
    w=World(lambda i,x:ans[i][ix[x]],T,{},[],[tuple(r.randrange(4) for _ in range(r.randint(1,30))) for _ in range(30)],f"dev{k}"); w.beh=None; keep(w,"x"); return w,F,law,callers
if __name__=="__main__":
    for k in sys.argv[2].split(","):
        for a in sys.argv[1].split(","):
            w,F,law,callers=selfmade(k); A=arm(a); s=Loop(w,A,float(sys.argv[3]),feedback=a!="P",M=int(sys.argv[4]) if len(sys.argv)>4 else 500000).run(); h=[f["how"] for f in s.found]; wrong=sum(any(G.safe(p,x,w.inv)!=y for x,y in F[i]) for i,p in w.solved.items()); print("dev",k,a,"solved",len(w.solved),"of",w.n,"{direct %d alone %d group %d}"%tuple(map(h.count,("direct","alone","group"))),"wrong",wrong,"last at",s.found[-1]["at"] if s.found else None,__import__("resource").getrusage(0).ru_maxrss//1024,{q:s.stat[q] for q in("rounds","groups","left","expansions","cpu")},s.v.about,"callers",[len(c) for c in callers],flush=True)
