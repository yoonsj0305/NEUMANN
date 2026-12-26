"""AR25: re-score stored specs with the corrected FACT predictor (unit template from the spec's data). Runs unchanged;
output <runs>/../rescored_<arm>.json. Usage: python3 l3ar25_rescore.py <runs> <arm>"""
import json, os, sys, collections
import l3ar_harness as H, l3ar25_domain as D

runs, arm = sys.argv[1], sys.argv[2]
SETS = D.SETS
tup = lambda v: tuple(tup(a) for a in v) if isinstance(v, list) else v
out, ch = {}, []
for s in SETS:
    p = f"{runs}/{s}_{arm}.json"
    if not os.path.exists(p):
        continue
    T = {(t.name, t.generation): t for t in D.tasks_of(s)}
    for e in json.load(open(p)):
        if (e.get("spec") or {}).get("form") != "FACT":
            continue
        t = T[(e["name"], e["generation"])]
        v, n = H.score(t, e["spec"], e["status"], t._fit(), [(tup(x), tup(y)) for x, y in e["trace"]])
        out[f"{s}/{e['name']}/{e['generation']}"] = [e["verdict"], v]
        if v != e["verdict"]:
            ch.append([s, e["name"], e["verdict"], v])
json.dump({"rescored_FACT": out, "changed": ch}, open(os.path.join(runs, "..", f"rescored_{arm}.json"), "w"), indent=1)
print(len(out), "FACT answers rescored; changed:", ch)
