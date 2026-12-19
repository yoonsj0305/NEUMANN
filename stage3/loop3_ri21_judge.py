"""Apply results/LOOP3/RI_V21_DEV_CONTRACT.md (frozen) to results/LOOP3/ri21_dev/."""
import json, os, glob
D = "results/LOOP3/ri21_dev"
C = ["Ra", "Da", "RI1", "RI2", "RI2m"]
R, SUP = {}, {}
for f in glob.glob(f"{D}/*_s[123].json"):
    d = json.load(open(f)); R[(d["cond"], d["domain"], d["seed"])] = d
for f in glob.glob(f"{D}/*_s[123].sup.json"):
    b = os.path.basename(f)[:-9]; c, dom, s = b.split("_"); SUP[(c, dom, "dev" + s[1])] = json.load(open(f))
ae = lambda d: {k for k, v in d.get("solved", {}).items() if v.get("audit_exact")}
missing = [k for k in SUP if k not in R or R[k].get("status") != "ok"]
out = {"failed_or_oom": missing, "table": {}}
for dom in ("rel", "nat", "list"):
    for c in C + (["ORC"] if dom == "rel" else []):
        ks = [(c, dom, f"dev{s}") for s in (1, 2, 3)]
        out["table"][f"{dom}/{c}"] = {
            "audit_exact": sum(len(ae(R[k])) for k in ks if k in R),
            "audit_fail": sum(sum(1 for v in R[k].get("solved", {}).values() if not v.get("audit_exact")) for k in ks if k in R),
            "sup_cpu": round(sum(SUP[k]["cpu"] for k in ks if k in SUP)),
            "max_rss_mb": max([SUP[k]["maxrss_mb"] for k in ks if k in SUP] or [0]),
            "queries": sum(R[k].get("queries", 0) for k in ks if k in R),
            "unknown_causes": [R[k].get("unknown_causes") for k in ks if k in R],
            "caught_by_layer": [R[k].get("caught_by_layer") for k in ks if k in R]}
c1 = sum(sum(1 for v in d.get("solved", {}).values() if not v.get("audit_exact")) for k, d in R.items() if k[0] == "RI2") == 0
gain = {}
for dom in ("rel", "nat", "list"):
    g = []
    for s in ("dev1", "dev2", "dev3"):
        k = ("RI2", dom, s)
        if k not in R or ("Ra", dom, s) not in R or ("RI1", dom, s) not in R:
            continue
        new = ae(R[k]) - ae(R[("Ra", dom, s)]) - ae(R[("RI1", dom, s)])
        g += [(s, t) for t in new if R[k]["solved"][t]["via"] == "intermediate"]
    gain[dom] = g
c2 = sum(1 for dom in gain if gain[dom]) >= 2
tg = [(dom, s, t) for dom in gain for s, t in gain[dom]]
lost = [x for x in tg if not R[("RI2", x[0], x[1])]["ablation"].get(x[2], {}).get("resolved_without_audited", True)]
c3 = len(tg) > 0 and len(lost) >= 0.5 * len(tg)
succ = sum(sum(1 for v in d.get("solved", {}).values() if v.get("via") == "intermediate") for k, d in R.items() if k[0] == "RI2")
rec = [(dom, s) for dom in ("rel", "nat", "list") for s in ("dev1", "dev2", "dev3")
       if ("RI2", dom, s) in R and ("RI2m", dom, s) in R and ae(R[("RI2", dom, s)]) - ae(R[("RI2m", dom, s)])]
c4 = "UNKNOWN" if succ < 5 else (len(rec) >= 1)
def per(c):
    ks = [k for k in SUP if k[0] == c]
    n = sum(len(ae(R[k])) for k in ks if k in R)
    return sum(SUP[k]["cpu"] for k in ks) / max(1, n)
c5 = per("RI2") <= per("Ra")
c6 = not missing
dev_pass = c1 and c2 and c3 and c5 and c6 and c4 is not False
out.update({"decomposition_gains": gain, "ablation_lost": lost, "intermediate_successes_RI2": succ,
            "recursion_cases": rec, "sup_cpu_per_audit_exact": {c: round(per(c), 1) for c in C},
            "criteria": {"1_correct": c1, "2_decomposition_2domains": c2, "3_causal": c3, "4_recursion": c4,
                         "5_efficiency": c5, "6_memory": c6},
            "dev_pass": dev_pass if c4 != "UNKNOWN" or not dev_pass else "pass (recursion unmeasured)"})
json.dump(out, open("results/LOOP3/ri21_dev_verdict.json", "w"), indent=1, default=str)
print(json.dumps({k: out[k] for k in ("failed_or_oom", "decomposition_gains", "ablation_lost",
                                      "intermediate_successes_RI2", "recursion_cases", "sup_cpu_per_audit_exact",
                                      "criteria", "dev_pass")}, indent=1, default=str))
for k, v in out["table"].items():
    print(k, {x: v[x] for x in ("audit_exact", "audit_fail", "sup_cpu", "max_rss_mb", "queries")})
