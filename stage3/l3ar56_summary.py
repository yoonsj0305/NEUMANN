"""AR56 summary: counts, cross-table with the metadata classes, evidence lists. Reads the audit shards only."""
import json, glob, collections
rows = [json.loads(l) for l in open("results/L3/ar56/audit_0of1.jsonl")]
meta = lambda r: "recurrence" if r["meta_recurrence"] else ("vocabulary" if r["meta_vocabulary"] else "other")
out = {"n": len(rows), "class": dict(collections.Counter(r["class"] for r in rows)),
       "cross": {f"{m}/{c}": v for (m, c), v in collections.Counter((meta(r), r["class"]) for r in rows).items()},
       "completed_size": dict(collections.Counter(r["completed_size"] for r in rows)),
       "computation_lags": dict(collections.Counter(tuple(r["good_lags"]) for r in rows if r["class"] == "computation")),
       "computation_min_size": dict(collections.Counter(r["good_min_size"] for r in rows if r["class"] == "computation")),
       "evidence": {c: [(r["set"], r["id"], r["name"][:50], r["good"][:1] or r["bad"][:1], r["n_good"], r["n_bad"]) for r in rows if r["class"] == c]
                    for c in ("computation", "information", "expressivity", "undetermined")}}
for k, v in out.items():
    print(k, json.dumps(v)[:3000])
json.dump(out, open("results/L3/ar56/summary.json", "w"), indent=1)
