"""Measured tables with conditions, the same hidden rows as prototype 4: python3 test/measured.py <old|new> <seeds> <out.json> [tables]"""
import sys,os,json,time,glob,warnings; warnings.filterwarnings("ignore"); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+"/.."); from several import *; P4=os.path.dirname(os.path.abspath(__file__))+"/../../prototype4"; sys.path.append(P4); import data
from compare import hide,edge
def main(which,seeds,out,only=None):
    D=data.T if which=="old" else data.NEW; O=[]; st=Store(os.environ.get("STORE"))
    for nm in D:
        if only and nm not in only: continue
        d=D[nm](); X,y,c,G=d["X"][:,0],d["y"],d["c"],d["G"]
        for sd in seeds:
            o=dict(table=nm,seed=sd)
            for part in("random","edge"):
                h=hide(y,c,G,sd) if part=="random" else edge(d["X"],c,G); a=~h; r=several(X[a],y[a],c[a],G,st,seed=sd); o[part]=dict(test=nmse(r["predict"](X[h],c[h]),y[h]),look=nmse(r["look"](X[h],c[h]),y[h]),cpu=r["cpu"],text=r["text"],trust=r["trust"],differ=r["differ"])
            for M in("gp","p4"):
                f=glob.glob(f"{P4}/run/cmp_{M}_{nm.replace(' ','-')}_*_{sd}.json"); z=json.load(open(f[0])) if f else {}; [o[p].update({M:z[p]["said"],M+"_cpu":z[p]["cpu"]}) for p in("random","edge") if p in z]
            O.append(o); json.dump(O,open(out,"w")); q=lambda p:" ".join(f"{k} {o[p].get(k,float('nan')):.4f}" for k in("test","look","gp","p4")); print(f"{nm:22s} {sd} in: {q('random')} | beyond: {q('edge')} | {o['random']['cpu']:.1f}s {o['random']['trust']['inside'][:1]} {(o['random']['text'] or '')[:70]}",flush=True)
    for p in("random","edge"):
        for M in("gp","p4","look"): k=[(o[p]["test"],o[p][M]) for o in O if M in o[p]]; print(p,"against",M,"closer in",sum(a<b for a,b in k),"of",len(k),"ratio",round(float(np.exp(np.mean([math.log(a/b) for a,b in k]))),3) if k else "")
    print("cpu per table",round(np.mean([o[p]["cpu"] for o in O for p in("random","edge")]),1))
if __name__=="__main__": a=sys.argv; main(a[1],[int(s) for s in a[2].split(",")],a[3],a[4].split(",") if len(a)>4 else None)
