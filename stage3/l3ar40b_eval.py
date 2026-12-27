"""AR40b evaluation (C40b; C29R/C39 runs of AR40) (contract results/L3/L3_AR40_CONTRACT.md)."""
import json, collections
R = "results/L3/ar40/runs"
import os
RB = "results/L3/ar40/runs_b"
OLD = ["X21", "X22", "R24", "L26", "probe", "eval1", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3"]
NEW = ["S3N"]
_d = lambda a: RB if a == "C40b" else R
load = lambda s, a: {(e["name"], e["generation"]): e for e in json.load(open(f"{_d(a)}/{s}_{a}.json"))}
AR38G = [("E2", "D2-2-wrong-g2"), ("R1", "R1-7-correct-g3"), ("S3", "S3-3-g3")]


def revs(s, a):
    return {e["name"]: (e["revision"] or {}).get("revises") and (e["revision"].get("via") or "revise")
            for e in json.load(open(f"{_d(a)}/{s}_{a}.json")) if e.get("revision")}


def compare(sets, arm, base="C29R"):
    o = {"loss": [], "new_wrong": [], "gain": []}; c = collections.Counter()
    for s in sets:
        a, b = load(s, base), load(s, arm)
        for k in a:
            va, vb = a[k]["verdict"], b[k]["verdict"]
            if va == "VERIFIED" and vb != "VERIFIED": o["loss"].append([s, k[0], vb])
            if vb == "WRONG" and va != "WRONG": o["new_wrong"].append([s, k[0], va])
            if vb == "VERIFIED" and va != "VERIFIED": o["gain"].append([s, k[0], va, (b[k].get("spec") or {}).get("src")])
            m = b[k].get("maintenance") or {}
            c["maint_calls"] += bool(m); c["maint_cpu"] += m.get("cpu", 0) or 0
            c["maint_memories_checked"] += m.get("memories_checked", 0); c["maint_revisions"] += bool(m.get("revises"))
            c["maint_rejected_disagree"] += m.get("rejected_disagrees_with_solution", 0)
            c["library_in_sum"] += b[k].get("library_in") or 0
            c["cpu"] += b[k]["worker_task_cpu"] or 0; c["cpu_base"] += a[k]["worker_task_cpu"] or 0
            c["q"] += b[k]["queries"]; c["q_base"] += a[k]["queries"]
            c["V"] += vb == "VERIFIED"; c["W"] += vb == "WRONG"; c["V_base"] += va == "VERIFIED"; c["W_base"] += va == "WRONG"
    o["agg"] = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in c.items()}
    o["revisions"] = {s: {"base": revs(s, base), arm: revs(s, arm)} for s in sets}
    o["revisions_missing"] = [[s, n] for s in sets for n in revs(s, base) if n not in revs(s, arm)
                              and not any(n.rsplit("-g", 1)[0] == m.rsplit("-g", 1)[0] for m in revs(s, arm))]
    return o


out = {}
for arm in ("C39", "C40", "C40b"):
    out[arm] = {"old": compare(OLD, arm), "new": compare(NEW, arm)}
    vm = {(s, k[0]): load(s, arm)[k]["verdict"] for s in OLD for k in load(s, arm)}
    out[arm]["S3-0-g4"] = vm.get(("S3", "S3-0-g4"))
    out[arm]["AR38_bidir_gains_now"] = {f"{s}/{n}": vm.get((s, n)) for s, n in AR38G}
c = out["C40b"]
out["P0_old_yes"] = (not c["old"]["loss"] and not c["old"]["new_wrong"] and c["S3-0-g4"] == "VERIFIED"
                     and all(v == "VERIFIED" for v in c["AR38_bidir_gains_now"].values()))
out["P0_new_yes"] = not c["new"]["loss"] and not c["new"]["new_wrong"] and not c["new"]["revisions_missing"]
out["P0_yes"] = out["P0_old_yes"] and out["P0_new_yes"]
out["P2_new_lineages_informative"] = bool(out["C39"]["new"]["loss"] or out["C39"]["new"]["revisions_missing"])
L = json.load(open("results/L3/ar38/laws.json")); acq = round(sum(L[d]["cpu"] for d in L), 1)
out["lifecycle_cpu_old"] = {a: round(acq + out[a]["old"]["agg"]["cpu"], 1) for a in ("C39", "C40", "C40b")}
out["lifecycle_cpu_old"]["C29R"] = out["C40"]["old"]["agg"]["cpu_base"]
json.dump(out, open("results/L3/ar40/summary_b.json", "w"), indent=1)
for k, v in out.items(): print(k, json.dumps(v)[:3000])
