"""AR37 evaluation (contract results/L3/L3_AR37_CONTRACT.md)."""
import json, collections
A = json.load(open("results/L3/ar37/laws.json"))
rows = [json.loads(l) for l in open("results/L3/ar37/rows.jsonl")]
r36 = {(r["set"], r["task"], r["gen"]): r for r in (json.loads(l) for l in open("results/L3/ar36/rows_run2.jsonl")) if "ENUM" in r}
out = {"intervals": {d: {k: v.get("verified") for k, v in A[d]["log"].items() if v.get("form") == "interval" and f"{k}" in A[d]["laws"]} for d in A},
       "acq_cpu": {d: A[d]["cpu"] for d in A}}
out["intervals_all_sound"] = all(v and v["miss"] == 0 and v["unsound"] == 0 for d in out["intervals"] for v in out["intervals"][d].values())
for dom in ("rel", "nat", "list", "ALL"):
    R = [r for r in rows if dom == "ALL" or r["dom"] == dom]
    c = collections.Counter()
    for r in R:
        for a in ("ENUM", "B0", "BLS", "BL2"):
            c[a + "_ok"] += bool(r[a]["ok"]); c[a + "_wrong"] += r[a]["ok"] is False; c[a + "_cpu"] += r[a]["cpu"] or 0
            c[a + "_err"] += "error" in r[a]
        c["BLS_ok_lost_in_BL2"] += bool(r["BLS"]["ok"]) and not r["BL2"]["ok"]
        c["BL2_ok_not_BLS"] += bool(r["BL2"]["ok"]) and not r["BLS"]["ok"]
        c["ENUM_ok_BL2_not"] += bool(r["ENUM"]["ok"]) and not r["BL2"]["ok"]
        c["BL2_ok_ENUM_not"] += bool(r["BL2"]["ok"]) and not r["ENUM"]["ok"]
    out[dom] = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in c.items()}; out[dom]["tasks"] = len(R)
lost36 = [k for k, r in r36.items() if r["dom"] == "rel" and r["ENUM"]["ok"] and not r["BL"]["ok"]]
cur = {(r["set"], r["task"], r["gen"]): r for r in rows}
out["rel_AR36_losses"] = len(lost36); out["rel_recovered_by_BL2"] = sum(1 for k in lost36 if k in cur and cur[k]["BL2"]["ok"])
acq = sum(A[d]["cpu"] for d in A)
out["lifecycle"] = {"ENUM": out["ALL"]["ENUM_cpu"], "BL2_use": out["ALL"]["BL2_cpu"], "acq": round(acq, 1), "BL2_total": round(out["ALL"]["BL2_cpu"] + acq, 1),
                    "rel_only": {"ENUM": out["rel"]["ENUM_cpu"], "BL2_total": round(out["rel"]["BL2_cpu"] + A["rel"]["cpu"], 3)}}
out["answer"] = {"1_sound": out["intervals_all_sound"], "2_recovered>=19": out["rel_recovered_by_BL2"] >= 19,
                 "3_no_loss_vs_BLS": out["ALL"]["BLS_ok_lost_in_BL2"] == 0, "3_wrong_le_BLS": out["ALL"]["BL2_wrong"] <= out["ALL"]["BLS_wrong"]}
json.dump(out, open("results/L3/ar37/summary.json", "w"), indent=1)
for k, v in out.items(): print(k, v)
