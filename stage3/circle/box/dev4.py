import pickle; from loop import *; import scan; D=pickle.load(open(B_+"/run/own.pkl","rb"))
def lang_(w): forget(); [made(scan.undump(dict(machine=h))) for h in D[w]["m"]]; [made(Word(q)) for q in dict.fromkeys(D[w]["P0"]) if len(names(q))>1]; return Bench2(D[w]["X"])
for w in sys.argv[1:]:
    t=time.process_time(); B=lang_(w); Im=Images(KBB); ids=lambda v:[vid(tuple(y)) if y is not None else -1 for y in v]; St=prepare(B,{n:ids(v) for n,v in D[w]["rows"].items()}); out=concepts(St,Im,St); Z=boxes(out,St); t1=time.process_time(); keep_=dict(MADE); forget(); W_,M,Zz=open_world(w); [(MADE.__setitem__(k,r),G.UNARY.__setitem__(k,r)) for k,r in keep_.items()]; print(w,"boxes",len(Z),"cpu",round(t1-t,1),flush=True)
    for z in Z:
        t=time.process_time(); r=inside(B,z["H"]); L.reset(); say=""
        if r:
            p,m=r
            if m is not None: G.UNARY["T0"]=m
            for side,n in(("wa",z["a"]),("wb",z["b"])):
                q=sub(sub(through(list(z[side][0]),"HOLE") if False else p,"x"),"x"); f=wrapx(*z[side])(("BX","x")); 
                def ins(t_): return "x" if t_=="x" else sub(p,ins(t_[1])) if t_[0]=="BX" else (t_[0],)+tuple(ins(c) for c in t_[1:])
                g=ins(f); a=fits(g,D[w]["E"][n]); say+=f" | problem {n}: holds {a} right {strict_p(W_,M,Zz[n],g) if a else '-'}"
            G.UNARY.pop("T0",None); say+=f" {p} machine {m is not None} hidden {next((h for h in M if m is not None and same_far(m,M[h])),None)}"
        print("  ",(z["a"],z["b"]),round(z["score"]-z["price"]),"places",len(z["H"]),"inside",bool(r),round(time.process_time()-t,1),say,flush=True)
