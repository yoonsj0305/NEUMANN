"""Do discoveries make discoveries possible? python3 test/generations.py <out.json> <scatter> <folder> [passes]
All systems of a life are met with an empty head: what is understood is the first generation. It is told to that head, which sleeps, and only those that were not understood are met again, on the very same records and with nothing else changed: what is understood now was made possible by the first generation. So it goes on; the third is what the second made possible. Nothing is drawn at random between the passes: the same knowledge would give the same answers."""
import sys,os,json,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[os.environ.get("NEUMANN",T_+"/.."),T_]
import multiprocessing as mp,others; from life import lab_; from neumann import Neumann,spoken
def meet(z):
    import time; home,p,sc=z; n=Neumann(home); t=time.process_time(); no=[]
    try: A,_=n.explore(lab_(p,sc),p["U"][0],[f"u{j+1}" for j in range(p["d"])],frm=p["id"],keep=False); E=spoken(A); off=others.rights(p,E); K=[bool(a.law or getattr(a,"known",False)) for a in A.values()]
    except Exception: E=[None]*p["d"]; off=[9.]*p["d"]; K=[False]*p["d"]
    return dict(id=p["id"],e=E,off=[float(x) for x in off],known=K,cpu=time.process_time()-t)
if __name__=="__main__":
    from sayings import heard; out,sc,home=sys.argv[1],float(sys.argv[2]),sys.argv[3]; P=others.load(os.environ.get("LIFE","life")); os.makedirs(home,exist_ok=True); n=Neumann(home); n.save(); left=P; best={}; O=[]
    for g in range(int(sys.argv[4]) if len(sys.argv)>4 else 4):
        with mp.get_context("fork").Pool(int(os.environ.get("JOBS",2))) as q: R=q.map(meet,[(home,p,sc) for p in left],chunksize=1)
        new=[]
        for r in R:
            was=best.get(r["id"],[False]*len(r["known"])); gain=[j for j,(k,w) in enumerate(zip(r["known"],was)) if k and not w]
            if gain: best[r["id"]]=[a or b for a,b in zip(was,r["known"])]; heard(n.store,[e if k else None for e,k in zip(r["e"],r["known"])],r["id"]) if sum(r["known"])>=sum(was) else None; new.append((r["id"],gain,[r["off"][j]<.03 for j in gain],all(best[r["id"]]),[r["e"][j] for j in gain]))
        lost=sum(any(w and not k for w,k in zip(best.get(r["id"],[]),r["known"])) for r in R); left=[p for p in left if not all(best.get(p["id"],[False]))]
        s,_=n.sleep(learn=True,retry=False); n.save(); O.append(dict(generation=g+1,met=len(R),cpu=sum(r["cpu"] for r in R),laws=sum(len(x[1]) for x in new),laws_right=sum(sum(x[2]) for x in new),systems=sum(x[3] for x in new),not_again=lost,new=new,slept=s)); json.dump(O,open(out,"w"),indent=0); print({k:v for k,v in O[-1].items() if k!="new"},flush=True)
        if not new: break
