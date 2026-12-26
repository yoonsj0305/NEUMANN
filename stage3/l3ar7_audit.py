import json, sys, glob, collections
sys.path.insert(0, "/home/claude/neumann/stage3")
import l3ar_harness as H, loop3, l3s7_axiom as S7, l3s15_axiom as C15
tasks = {}
def task(s, name):
    if s not in tasks:
        tasks[s] = {t.name: t for t in (H.family_tasks(s) if s in ("E1","E2","R1","R2","S1","TC","S2","S3") else H.public_tasks(s))}
    return tasks[s][name]
out = collections.Counter(); ex = []
for f in sorted(glob.glob(sys.argv[1])):
    for r in json.load(open(f)):
        sp = r.get("spec")
        if not sp: continue
        t = task(r["set"], r["name"]); loop3.set_dom(t.domain)
        p = S7.predictor(S7._norm(sp))
        obs = list(t._fit()) + [(H.tup(x), H.tup(y) if isinstance(y, list) else y) for x, y in (r.get("trace") or [])]
        bad = []
        for x, y in obs:
            if y is None or C15._big(y): continue
            try: v = p(x)
            except Exception: v = "EXC"
            if v != y: bad.append((x, y, v))
        out[(r["set"], "conflict" if bad else "ok")] += 1
        if bad: ex.append((r["set"], r["name"], r["verdict"], len(bad), [b in t._fit() or "fit" for b in []], repr(bad[0])[:120], "fit" if bad[0][:2] in [(a,b) for a,b in t._fit()] else "query"))
print(dict(out)); 
for e in ex[:30]: print(e)
