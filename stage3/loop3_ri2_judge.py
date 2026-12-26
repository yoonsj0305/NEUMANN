"""Apply results/LOOP3/RI_V2_DEV_CONTRACT.md (frozen) to results/LOOP3/ri2_dev/."""
import json, os, glob
D = "results/LOOP3/ri2_dev"
C = ["Ra", "Da", "RI1", "RI2", "RI2m"]
R = {}
for f in glob.glob(f"{D}/*_s[123].json"):
    d = json.load(open(f)); R[(d["cond"], d["domain"], d["seed"])] = d
logs_failed = [os.path.basename(f) for f in glob.glob(f"{D}/*.log") if "TIMEOUT_OR_ERROR" in open(f).read()]
ae = lambda d: {k for k, v in d.get("solved", {}).items() if v.get("audit_exact")}
out = {"failed_runs": logs_failed, "oom": [k for k, d in R.items() if d.get("status") == "OOM"], "table": {}}
for dom in ("rel", "nat", "list"):
    for c in C + (["ORC"] if dom == "rel" else []):
        runs = [R[(c, dom, f"dev{s}")] for s in (1, 2, 3) if (c, dom, f"dev{s}") in R]
        out["table"][f"{dom}/{c}"] = {
            "runs": len(runs),
            "audit_exact": sum(len(ae(d)) for d in runs),
            "accepted": sum(len(d.get("solved", {})) for d in runs),
            "audit_fail": sum(sum(1 for v in d.get("solved", {}).values() if not v.get("audit_exact")) for d in runs),
            "cpu": round(sum(d.get("cpu", 0) + d.get("ablation_cpu", 0) + d.get("judge_cpu", 0) for d in runs)),
            "queries": sum(d.get("queries", 0) for d in runs)}
# criteria
c1 = sum(sum(1 for v in d.get("solved", {}).values() if not v.get("audit_exact")) for k, d in R.items() if k[0] == "RI2") == 0
gain = {}
for dom in ("rel", "nat", "list"):
    g = []
    for s in (1, 2, 3):
        k = ("RI2", dom, f"dev{s}")
        if k not in R or ("Ra", dom, f"dev{s}") not in R or ("RI1", dom, f"dev{s}") not in R:
            continue
        d = R[k]
        new = ae(d) - ae(R[("Ra", dom, f"dev{s}")]) - ae(R[("RI1", dom, f"dev{s}")])
        g += [(f"dev{s}", t) for t in new if d["solved"][t]["via"] == "intermediate"]
    gain[dom] = g
c2 = sum(1 for dom in gain if gain[dom]) >= 2
tg = [(dom, s, t) for dom in gain for s, t in gain[dom]]
lost = [x for x in tg if not R[("RI2", x[0], x[1])]["ablation"].get(x[2], {}).get("resolved_without", True)]
c3 = len(tg) > 0 and len(lost) >= 0.5 * len(tg)
rec = [(dom, s) for dom in ("rel", "nat", "list") for s in ("dev1", "dev2", "dev3")
       if ("RI2", dom, s) in R and ("RI2m", dom, s) in R and ae(R[("RI2", dom, s)]) - ae(R[("RI2m", dom, s)])]
c4 = len(rec) >= 1
def per(c):
    runs = [d for k, d in R.items() if k[0] == c]
    n = sum(len(ae(d)) for d in runs)
    return sum(d.get("cpu", 0) + d.get("ablation_cpu", 0) + d.get("judge_cpu", 0) for d in runs) / max(1, n)
c5 = per("RI2") <= per("Ra")
c6 = not out["oom"] and not logs_failed
out.update({"decomposition_gains": gain, "ablation_lost": lost, "recursion_cases": rec,
            "cpu_per_audit_exact": {c: round(per(c), 1) for c in C},
            "criteria": {"1_correct": c1, "2_decomposition_2domains": c2, "3_causal": c3, "4_recursion": c4,
                         "5_efficiency(report)": c5, "6_memory": c6},
            "dev_pass": c1 and c2 and c3 and c4 and c6})
json.dump(out, open("results/LOOP3/ri2_dev_verdict.json", "w"), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
