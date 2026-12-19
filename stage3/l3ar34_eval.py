"""AR34 evaluation (contract results/L3/L3_AR34_CONTRACT.md)."""
import json, collections
ACQ = 32.1     # contract: lifecycle uses the larger measured acquisition cost
out = {}
for name, p in (("sets", "results/L3/ar34/rows_run2.jsonl"), ("G34", "results/L3/ar34/rows_G34.jsonl")):
    rows = [json.loads(l) for l in open(p)]
    c = collections.Counter(r["outcome"] for r in rows)
    u = collections.Counter()
    for r in rows:
        for k, v in (r.get("used") or {}).items():
            u[k] += v
    out[name] = {"tasks": len(rows), "outcomes": dict(c),
                 "cpu_enum": round(sum(r.get("cpu_enum", 0) for r in rows), 2), "cpu_bidir": round(sum(r.get("cpu_bidir", 0) for r in rows), 2),
                 "hidden_wrong_enum": sum(1 for r in rows if r.get("enum_hidden_ok") is False),
                 "hidden_wrong_bidir": sum(1 for r in rows if r.get("bidir_hidden_ok") is False),
                 "enum_only": [r["task"] + "/g" + str(r["gen"]) for r in rows if r["outcome"] == "ENUM only"],
                 "memory": sum(1 for r in rows if r["outcome"] == "MEMORY"), "preimage_use": dict(u),
                 "max_task_bidir": max(r.get("cpu_bidir", 0) for r in rows)}
E = out["sets"]["cpu_enum"] + out["G34"]["cpu_enum"]; Bd = out["sets"]["cpu_bidir"] + out["G34"]["cpu_bidir"]
out["lifecycle"] = {"enum": round(E, 2), "bidir_plus_acquisition": round(Bd + ACQ, 2), "ratio": round((Bd + ACQ) / E, 3),
                    "ratio_without_acquisition": round(Bd / E, 3)}
json.dump(out, open("results/L3/ar34/summary.json", "w"), indent=1)
for k, v in out.items(): print(k, v)
