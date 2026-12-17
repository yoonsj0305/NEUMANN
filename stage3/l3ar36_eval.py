"""AR36 evaluation (contract results/L3/L3_AR36_CONTRACT.md)."""
import json, collections
A35 = json.load(open("results/L3/ar35/acquisition.json")); A36 = json.load(open("results/L3/ar36/laws.json"))
out = {"replication": {d: {"same_set": sorted(A35[d]["laws"]) == sorted(A36[d]["laws"]), "laws": sorted(A36[d]["laws"]),
                           "verify_miss": {k: v.get("verified", {}).get("miss") for k, v in A36[d]["log"].items() if v.get("law") not in (None, "None")},
                           "acq_cpu": A36[d]["cpu"]} for d in ("rel", "list", "nat")}}
rows = [json.loads(l) for l in open("results/L3/ar36/rows_run2.jsonl")]
for dom in ("rel", "list", "nat", "ALL"):
    R = [r for r in rows if (dom == "ALL" or r["dom"] == dom) and "ENUM" in r]
    c = collections.Counter()
    for r in R:
        for a in ("ENUM", "B0", "BL"):
            c[a + "_found"] += r[a]["found"]; c[a + "_ok"] += bool(r[a]["ok"]); c[a + "_wrong"] += r[a]["ok"] is False
            c[a + "_cpu"] += r[a]["cpu"]
        c["causal_BL_ok_B0_not"] += bool(r["BL"]["ok"]) and not r["B0"]["found"]
        c["ENUM_ok_BL_not"] += bool(r["ENUM"]["ok"]) and not r["BL"]["ok"]
        c["BL_ok_ENUM_not"] += bool(r["BL"]["ok"]) and not r["ENUM"]["ok"]
    out[dom] = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in c.items()}
    out[dom]["tasks"] = len(R)
out["errors"] = sum(1 for r in rows if "ERROR" in r); out["memory"] = sum(1 for r in rows if r.get("MEMORY"))
acq = sum(A36[d]["cpu"] for d in ("rel", "list", "nat"))
out["total"] = {"ENUM_cpu": out["ALL"]["ENUM_cpu"], "BL_cpu": out["ALL"]["BL_cpu"], "acquisition_cpu": round(acq, 1),
                "BL_plus_acq": round(out["ALL"]["BL_cpu"] + acq, 1), "answer_yes": out["ALL"]["BL_ok"] >= out["ALL"]["ENUM_ok"] and out["ALL"]["BL_cpu"] + acq <= out["ALL"]["ENUM_cpu"]}
json.dump(out, open("results/L3/ar36/summary.json", "w"), indent=1)
for k, v in out.items(): print(k, v)
