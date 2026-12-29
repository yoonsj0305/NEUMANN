"""The pipe law read on Net3 is taken, as it is, to a real network ten times larger (ky4, Kentucky, 964 nodes). Only what belongs to that network is read there: its pumps and how much is drawn, from 10 ordinary states. Then pipes are closed.  python3 bigger.py <which pipes_*.json> <network> <closures>"""
import sys,json; from netlearn import *
k0=json.load(open(f"run/pipes_{sys.argv[1]}.json")); nm=sys.argv[2]; w=World("water "+nm); W=w.what; print(nm,len(W["nodes"]),"nodes",len(W["links"]),"links; pumps",[(l["name"],l["open"]) for l in W["links"] if l["kind"]=="pump"],"valves",sum(l["kind"]=="valve" for l in W["links"])); S0=states(w,10,1)
r=np.random.default_rng(1); B={}; seen=[]
for s in S0:
    o=w.ask(**s); H={n:v+.05*r.normal() for n,v in o["head"].items()}; seen.append((s,H,o["flow"]))
    for l in W["links"]:
        if l["kind"]=="pump" and o["flow"][l["name"]]>1e-6: B.setdefault(l["name"],[]).append((o["flow"][l["name"]]*(1+.02*r.normal()),H[l["b"]]-H[l["a"]]))
k=dict(k0,pumps={},own=None)
for p_,b in B.items():
    b=np.array(sorted(b)); g=understand(dict(X=b[:,:1],y=b[:,1],c=np.zeros(len(b),int),G=1,x=["flow"],yn="gain"),12,seed=1,log=lambda s:None,explain=False); k["pumps"][p_]=dict(e=g.e,sx=float(g.sx[0]),sy=g.sy,lo=float(b[:,0].min()),hi=float(b[:,0].max())); print("pump",p_,f"gain = {g.sy:.4g} * {g.text[:80]}")
nodes=[n for n in W["nodes"] if n in W["demand"]]; hv=lambda H:np.array([H[n] for n in nodes])
def off(d): 
    q=Whole(W,dict(k,drawn=d)); return float(np.sqrt(np.mean([(hv(q.ask(**s)["head"])-hv(H))**2 for s,H,_ in seen[:3]])))
t=time.time(); g=np.linspace(.3,1.7,15); v=[off(d) for d in g]; i=int(np.argmin(v)); 
for h in(.05,.02,.01): 
    for d in(g[i]-h,g[i]+h): e=off(d); g=np.r_[g,d]; v.append(e)
    i=int(np.argmin(v))
k["drawn"]=float(g[i]); print(f"drawn: {g[i]:.2f} times the map; heads missed by {v[i]:.3f} m in three of the ordinary states ({time.time()-t:.0f} s)")
Q=Whole(W,k); T=Whole(W,dict(k,drawn=1.),law=lambda q,u:10.667*u[0]*q**1.852/(u[2]**1.852*u[1]**4.871)); base=w.ask(); b=hv(base["head"]); m0=Q.ask(); print("as it is: missed by %.3f m"%np.sqrt(np.mean((hv(m0["head"])-b)**2)))
L=sorted([l for l in W["links"] if l["kind"]=="pipe" and l["open"] and l["length"]>5],key=lambda l:-abs(base["flow"][l["name"]])); E=[]
for l in L:
    if len(E)>=int(sys.argv[3]): break
    t=w.ask(closed=[l["name"]]); 
    if not t["ok"]: continue
    h=hv(t["head"]); mv=float(np.sqrt(np.mean((h-b)**2)))
    if h.min()<-50 or mv<.05: continue
    a=Q.ask(closed=[l["name"]])
    if not a["ok"]: print("  not answered:",l["name"],a["why"]); continue
    x=T.ask(closed=[l["name"]]); E.append((mv,float(np.sqrt(np.mean((hv(a["head"])-h)**2))),float(np.sqrt(np.mean((hv(x["head"])-h)**2))) if x["ok"] else np.nan))
E=np.array(E); print(f"{len(E)} closures: the whole moves by {np.sqrt(np.mean(E[:,0]**2)):.2f} m (rms), foreseen to {np.sqrt(np.mean(E[:,1]**2)):.3f} m (median {np.median(E[:,1]):.3f}); textbook law with the map's consumption {np.sqrt(np.nanmean(E[:,2]**2)):.3f} m"); json.dump(dict(E=E.tolist(),drawn=k["drawn"]),open(f"run/bigger_{nm}_{sys.argv[1]}.json","w"))
