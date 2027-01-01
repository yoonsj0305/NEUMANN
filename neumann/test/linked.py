"""Do discoveries make discoveries possible, in tables and in records alike? python3 test/linked.py <folder> <out.json> <passes> <world:part[:n]> ...
All problems are met with an empty head; what is understood is the first generation. It is told to that head, which sleeps (only its network learns), and only what was not understood is met again, the very same rows and records, nothing else changed: what is understood now, is so because of the generation before. And so on.
Then single links: of every law that came in a later generation and is right, is there ONE earlier law without which it is not understood? Asked without the network, which cannot be made to forget one law: with all that was known then, and with all but that one. A chain of three counts only if both links hold."""
import sys,os,json,time,copy,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); N_=os.environ.get("NEUMANN",T_+"/.."); sys.path[:0]=[N_,T_]
import multiprocessing as mp,numpy as np,both; from neumann import Neumann; from sayings import heard
SEEN={}
def rows_of(q):
    if q["w"]=="records": U=np.abs(np.array(q["p"]["U"],float)); return np.array(q["p"]["U"],float)
    return sys.modules[q["w"]].rows(q["p"])[0]
def tell(n,q,r): heard(n.store,[e if k else None for e,k in zip(r["e"],r["known"])],q["id"],**(dict(X=rows_of(q)) if q["w"]=="records" else dict(table=q["p"]["d"],X=rows_of(q))))
def go(z):
    F,q=z; n=Neumann(""); n.store.facts.update(F); r=both.meet(n,q,False); r["e"]=r["e"] or [None]; return r
def ask(Z,jobs):
    with mp.get_context("fork").Pool(jobs) as p: return p.map(go,Z,chunksize=1)
if __name__=="__main__":
    home,out,passes=sys.argv[1],sys.argv[2],int(sys.argv[3]); J=int(os.environ.get("JOBS",2)); Q=[q for z in sys.argv[4:] for q in both.world(z.split(":")[0],z.split(":")[1],int((z.split(":")+["99999"])[2]))]; os.makedirs(home,exist_ok=True); n=Neumann(home); n.save(); H=[{}]; G=[]; left=Q; of={}; import pickle
    if os.path.exists(out+'.pkl'): H,G,left,of=pickle.load(open(out+'.pkl','rb')) # it was interrupted: on from there
    for g in range(len(G),passes):
        if G and len(G[-1]['new'])<1: break
        t=time.time(); R=ask([(H[-1],q) for q in left],J); new=[]
        for q,r in zip(left,R):
            if any(r["known"]): tell(n,q,r)
            if r["e"] and all(r["known"]): new.append((q["id"],bool(r["ok"]))); of[q["id"]]=(g,q,r)
        left=[q for q in left if q["id"] not in of]; s=n.sleep(learn=True,retry=False)[0]; n.save(); H.append(copy.deepcopy({k:v for k,v in n.store.facts.items() if k in("sayings","forms","sense")})); G.append(dict(generation=g+1,met=len(R),understood=len(new),right=sum(k for _,k in new),by_world={w:[sum(1 for i,_ in new if of[i][1]["w"]==w),sum(k for i,k in new if of[i][1]["w"]==w)] for w in{q["w"] for q in Q}},cpu=sum(r["cpu"] for r in R),new=new)); print({k:v for k,v in G[-1].items() if k!="new"},round(time.time()-t),flush=True); json.dump(dict(G=G),open(out,"w"),default=float); pickle.dump((H,G,left,of),open(out+'.pkl','wb'))
        if len(new)<1: break
    bare_=lambda F:{k:v for k,v in F.items() if k!="sense"}
    def less(F,i): # all but what i taught
        F=copy.deepcopy(bare_(F)); F["sayings"]=[z for z in F.get("sayings",[]) if z["seen"]!=i]
        for k in list(F.get("forms",{})):
            if i in F["forms"][k]["seen"]: F["forms"][k]["seen"].remove(i); F["forms"][k]["seen"] or F["forms"].pop(k)
        return F
    from met import forms; from sayings import PLAIN,lit
    def sources(i,F): # earlier laws that share with it a form or a word that is not plain
        g,q,r=of[i]; K={k for e in r["e"] if e for k,_,z in forms(e) if len(k)>30}; n_=Neumann(""); n_.store.facts["sayings"]=[]; tell(n_,q,r); W={p for p in n_.store.facts["sayings"][0]["teaches"] if lit(p) not in PLAIN} if n_.store.facts["sayings"] else set()
        return [z["seen"] for z in F.get("sayings",[]) if W&set(z["teaches"]) or any(z["seen"] in F["forms"][k]["seen"] for k in K if k in F.get("forms",{}))]
    late=[i for i,(g,q,r) in of.items() if g>0 and r["ok"]]; B=ask([(bare_(H[of[i][0]]),of[i][1]) for i in late],J); holds=[i for i,r in zip(late,B) if r["ok"] and all(r["known"])]; L={}
    for i in holds:
        S=sources(i,H[of[i][0]])[:12]; R=ask([(less(H[of[i][0]],s),of[i][1]) for s in S],J); L[i]=[s for s,r in zip(S,R) if not(r["ok"] and all(r["known"]))]; print(i,of[i][0]+1,"rests on",[(s,of[s][0]+1) for s in L[i] if s in of],"of",len(S),flush=True); json.dump(dict(G=G,without_network=[len(late),len(holds)],links={k:[(s,of[s][0]+1 if s in of else 0) for s in v] for k,v in L.items()},generation={k:v[0]+1 for k,v in of.items()}),open(out,"w"),default=float)
    C=[(a,b,c) for c in L for b in L[c] if b in L for a in L[b]]; print("rest on one law:",sum(bool(v) for v in L.values()),"of",len(L),"; chains of three:",C)
    D=json.load(open(out)); D["chains"]=C; json.dump(D,open(out,"w"))
