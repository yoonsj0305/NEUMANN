"""Only one of two moving quantities is measured: is what moves beneath found? python3 test/beneath.py <knowledge> <part> out.json
Systems of two quantities, the second one is never shown; four records with 1 % scatter, the last kept aside. told: the last record is foretold to less than 1.5 scatters squared for each number, by laws of the seen quantity alone, or with what is supposed beneath."""
import sys,os,json,zlib,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]
import numpy as np,others,life,moving as mv; from neumann import Neumann
def one(z):
    home,p=z; n=Neumann(home if os.path.exists(home) else ""); lab=life.lab_(p,.01); g=np.random.default_rng(zlib.crc32(p["id"].encode())+99); X=np.r_[p["U"],p["V"]]; lo,hi=X.min(0),X.max(0); R=[others.seen(p,.01,0),others.seen(p,.01,1)]
    for _ in range(12):
        q=lab(lo+(hi-lo)*g.random(2)); R+=[q] if q else []
        if len(R)==4: break
    R=[(t,Z[:,:1]) for t,Z in R]
    try: a=mv.moving(R[:-1],n.store,sec=10.); alone=mv.foretold(a,R[-1]) if a["chi"]<9 else 9.; B=None if alone<1.5 else n.beneath([t for t,_ in R],[Z for _,Z in R],["seen"]); return dict(id=p["id"],what=p["what"],alone=alone,beneath=B and list(B.values())[0].miss,laws=B and [str(v.text) for v in B.values()],how=B and list(B.values())[0].how)
    except Exception as x: return dict(id=p["id"],broke=repr(x))
if __name__=="__main__":
    import multiprocessing as mp; a=sys.argv[1:]; P=[p for w in a[1].split("+") for p in others.load(w) if p["d"]==2]
    with mp.get_context("fork").Pool(2) as q: R=q.map(one,[(a[0],p) for p in P],chunksize=1)
    json.dump(R,open(a[2],"w"),indent=0,default=float); S=[r for r in R if "alone" in r]; print(len(R),"systems; told by the seen quantity alone",sum(r["alone"]<1.5 for r in S),"; not told so",sum(r["alone"]>=1.5 for r in S),", of these told with what is beneath",sum(r["alone"]>=1.5 and r["beneath"] is not None for r in S),"; broke",len(R)-len(S))
