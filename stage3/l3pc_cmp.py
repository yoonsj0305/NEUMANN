"""Phase C comparison of two runs in the common comparison format (frozen engine via l3pc_old.py, substrate via
nsub.run). Uses the independent Phase B checks (l3pb_diff) and the separate judge (l3pc_judge). Reports:
C2 capability (lost / new wrong / gained), structure and prediction differences, trace identity (every enumeration
call: tag, depth, leaves, target, max_ops, need, answer, applications), applications, CPU (C6 net, per tag), budget
interference (C5: lost tasks whose candidate run reached the cap), memory.
Usage: python3 l3pc_cmp.py <ref.json> <cand.json> [out.json]"""
import json, sys
import l3pb_diff as D
import l3pc_judge as J


def compare(ref_p, cand_p):
    R, C = json.load(open(ref_p)), json.load(open(cand_p))
    vr, vc = J.verdicts(R), J.verdicts(C)
    out = {"ref": R["engine"], "cand": C["engine"], "stream": R["stream"], "arm": R["arm"], "mode": [R["mode"], C["mode"]]}
    if all("verdict_inproc" in t for t in R["tasks"]):
        out["judge_vs_inproc_mismatch"] = [t["id"] for t in R["tasks"] if t["verdict_inproc"] != vr[t["id"]]]
    rows = lambda v: [{"id": k, "verdict": x} for k, x in v.items()]
    out["C2"] = D.c2_capability(rows(vr), rows(vc))
    out["solved"] = [sum(x == "VERIFIED" for x in vr.values()), sum(x == "VERIFIED" for x in vc.values())]
    out["wrong"] = [sum(x == "WRONG" for x in vr.values()), sum(x == "WRONG" for x in vc.values())]
    Rt, Ct = {t["id"]: t for t in R["tasks"]}, {t["id"]: t for t in C["tasks"]}
    out["struct_diff"] = [k for k in Rt if Rt[k]["struct"] != Ct[k]["struct"]]
    pdiff = []
    for k in Rt:
        pr, pc = dict((n, v) for n, v in Rt[k]["predictions"]), dict((n, v) for n, v in Ct[k]["predictions"])
        if any(pr[n] != pc[n] for n in pr if n in pc):
            pdiff.append(k)
    out["prediction_diff_on_common_indices"] = pdiff
    same_trace = [k for k in Rt if Rt[k]["calls"] == Ct[k]["calls"]]
    out["trace_identical_tasks"] = len(same_trace)
    first = next((k for k in Rt if Rt[k]["calls"] != Ct[k]["calls"]), None)
    if first:
        a, b = Rt[first]["calls"], Ct[first]["calls"]
        j = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        out["first_trace_divergence"] = {"task": first, "call": j, "ref": a[j] if j < len(a) else None, "cand": b[j] if j < len(b) else None}
    out["apps_identical_tasks"] = sum(1 for k in Rt if Rt[k]["apps"] == Ct[k]["apps"])
    rt, ct = R["totals"], C["totals"]
    out["process_cpu"] = [rt["process_cpu"], ct["process_cpu"], round(ct["process_cpu"] / rt["process_cpu"], 4)]
    out["solve_cpu"] = [round(sum(t["cpu"] for t in R["tasks"]), 2), round(sum(t["cpu"] for t in C["tasks"]), 2)]
    out["applications"] = [rt.get("applications"), ct.get("applications"), ct.get("virtual_apps")]
    out["C6_per_tag_cpu"] = D.c6_compute({k: v[2] for k, v in rt["per_tag"].items()}, {k: v[2] for k, v in ct["per_tag"].items()})
    k = R.get("k") or 0
    cap = lambda t, mode: (t["apps"] * k if mode == "wu" else t["cpu"]) >= 0.98 * 20.0
    out["C5_lost_at_cap"] = [x for x in out["C2"]["lost"] if cap(Ct[x], C["mode"])]
    out["maxrss_mb"] = [rt["maxrss_mb"], ct["maxrss_mb"]]
    return out


if __name__ == "__main__":
    o = compare(sys.argv[1], sys.argv[2])
    if len(sys.argv) > 3:
        json.dump(o, open(sys.argv[3], "w"), indent=1)
    print(json.dumps({k: v for k, v in o.items() if k not in ("first_trace_divergence",)}, default=str)[:1500])
    if "first_trace_divergence" in o:
        print("first divergence:", json.dumps(o["first_trace_divergence"])[:600])
