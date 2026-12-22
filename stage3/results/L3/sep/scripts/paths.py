"""which path the knowledge work of the lost tasks went to (diagnosis of the separation test, C-5 and C-5S at 20 s)"""
import sys, collections, json
sys.path.insert(0,"/home/claude/neumann/stage3")
import l3pc_act as A
from nsub import run as R
st, ids = sys.argv[1], sys.argv[2].split(",")
fit=R.fit_view(st); last=max(i for i,o in enumerate(fit) if o["id"] in ids)
for cfg in ("C5","C5S"):
    out,per=A.run_arm(fit[:last+1],cfg,1)
    ref={t["id"]:t for r in json.load(open(f"/home/claude/neumann/stage3/results/L3/sep/runs/{st}.json"))["runs"] if r["arm"]==("C-5" if cfg=="C5" else "C-5S") and r["factor"]==1 for t in r["tasks"]}
    assert all(t["apps"]==ref[t["id"]]["a"] and t["struct"]==ref[t["id"]]["s"] for t in out)
    for t,calls in zip(out,per):
        if t["id"] in ids:
            c=collections.Counter()
            for q in calls:
                k="own" if q["owner"] is None else ("short" if q["tag"]=="tiny" and q["depth"]==0 else "long" if q["tag"]=="concept" and q["depth"]==0 else "behind a residual")
                c[k]+=q["apps"]
            # searches behind residuals opened by knowledge, by item
            o=collections.Counter()
            for q in calls:
                if q["owner"] is not None and q["depth"]>0: o[q["owner"]]+=q["apps"]
            print(st,cfg,t["id"],"solved" if t["struct"] else "none","active",t["active"],{k:round(v/1e6,1) for k,v in c.items()},"| largest behind-residual items",[(k,round(v/1e6,1)) for k,v in o.most_common(4)])
