import pickle; from relate2 import *; D=pickle.load(open(B_+"/run/own.pkl","rb")); ws=sys.argv[1:]; import scan
def lang_(w): forget(); [made(scan.undump(dict(machine=h))) for h in D[w]["m"]]; [made(Word(q)) for q in dict.fromkeys(D[w]["P0"]) if len(names(q))>1]; return Bench2(D[w]["X"])
for i,w in enumerate(ws):
    t=time.process_time(); B=lang_(w); Im=Images(KBB); ids=lambda v:[vid(tuple(y)) if y is not None else -1 for y in v]; St=prepare(B,{n:ids(v) for n,v in D[w]["rows"].items()}); t1=time.process_time(); out=concepts(St,Im,St); t2=time.process_time(); o=ws[(i+1)%len(ws)]
    # chance: the same concepts tried on the problems of another world
    G2={}; 
    with_=[(n,v) for n,v in D[o]["rows"].items()]
    # another world's questions differ beyond the 85 short lists: only those are kept
    St2=prepare(B,{100+n:ids([y if k<85 else None for k,y in enumerate(v)]) for n,v in with_}); nul=concepts(St,Im,St2)
    F=D[w]["things"]; share={frozenset((z["a"],z["b"])) for z in F}; print(w,"questions",len(Im.U),"states",sum(map(len,St.values())),"cpu",round(t1-t,1),round(t2-t1,1),"| found",len(out),"| best by chance",[round(r["score"]-r["price"]) for r in nul[:3]],[ (r["hit"],r["new"]) for r in nul[:3]],"| pairs that truly share, with something to foretell",[tuple(s) for s in share],flush=True)
    c=collections.Counter()
    for r in out:
        k=frozenset((r["a"],r["b"])); c[k]+=1
        if c[k]<=1: print("   ",round(r["score"]-r["price"]),"score",round(r["score"]),"hit",r["hit"],"of",r["new"],"seen alike",r["same"],(r["a"],r["b"]),"TRUE" if k in share else "",[shelf_prog(r["Ba"]),shelf_prog(r["Bb"])],St[r["a"]][r["sa"]][1],St[r["b"]][r["sb"]][1])
        if len(c)>=9: break
