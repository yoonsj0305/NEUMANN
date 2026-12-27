"""The frozen loop D with one line changed: how much a step costs. In D every possible step from a state costs the same, log(how many + 1). Here the steps after which the problem foretells itself better cost less.
Everything else is the source of neural/deep/engine.py as it stands, taken at run time."""
import sys,os; HS=os.path.dirname(os.path.abspath(__file__)); DEEP=HS+"/../neural/deep"; sys.path[:0]=[DEEP]
import engine as EN; from engine import *; import inspect; sys.path.append(HS+"/../circle/box"); from kern import seeall,solve_
SP=ct.CDLL(HS+"/selfp.so"); GET=ct.cast(L.getv,ct.c_void_p)
OLD="for a in g: heapq.heappush(q,(c+math.log(len(g)+1),n,a)); n+=1"; NEW="for a,z in zip(g,s.price(g)): heapq.heappush(q,(c+z,n,a)); n+=1"
_src=inspect.getsource(Grow.round); assert _src.count(OLD)==1
import textwrap; exec(textwrap.dedent(_src).replace(OLD,NEW).replace("def round(s)","def round_self(s)"),EN.__dict__)
class Self(Grow):
    """kind: self | shuffled (the same prices, given to the wrong steps)"""
    def __init__(s,*a,kind="self",beta=10.,mix=.8,**k):
        super().__init__(*a,**k); s.kind,s.beta,s.mix=kind,beta,mix; s.tP=0.; s.nP=0; s.F_=seeall([val(int(k)) for k in s.pl]).astype(np.float32); s.inv_={}; s.rs=random.Random("shuffle"); s.spread=[]
    round=EN.__dict__["round_self"]
    def foretell(s,row):
        k=row>=0; n=int(k.sum()); m=k.tobytes()
        if n<20: return 0.
        if m not in s.inv_:
            if len(s.inv_)>3000: s.inv_.clear()
            s.inv_[m]=np.ascontiguousarray(solve_(s.F_[k],"deep",.003),np.float32)
        r=np.ascontiguousarray(row[k]); return SP.foretold(GET,P(r),n,P(s.inv_[m]))/len(row)
    def price(s,g):
        t=time.process_time(); n=len(g); row=np.empty(WW,np.int32); v=np.zeros(n)
        for j,a in enumerate(g): L.single(a,P(row)); L.slim(a); v[j]=s.foretell(row)
        s.nP+=n; s.spread.append(float(v.max()-v.min())) if n else None
        if s.kind=="shuffled": s.rs.shuffle(w:=list(range(n))); v=v[w]
        e=np.exp(s.beta*(v-v.max())) if n else v; p=(1-s.mix)/(n+1)+s.mix*(e/e.sum())*n/(n+1) if n else v; s.tP+=time.process_time()-t; return -np.log(p)
