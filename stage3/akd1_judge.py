"""AKD-1 verdict against AKD1_PREREG.md.
Strict: solved = judge present, no resource failure, every judged example exact (== 1.0).
A solved-but-not-strict result is REFUTED (a judged example wrong) or UNVERIFIED_RESOURCE (the judge ran out of memory);
neither counts as solved; only REFUTED is a false accept.
usage: python akd1_judge.py out.json [PRE] [streams comma-separated]"""
import sys, json, glob
from collections import Counter
PRE = sys.argv[2] if len(sys.argv) > 2 else "A1"
STREAMS = (sys.argv[3].split(",") if len(sys.argv) > 3 else ["s1", "s2", "ext"])
GROUP = {"ind": "arith/str", "rind": "arith/str", "fsm": "machine", "fin": "machine", "del": "delétang", "rasp": "rasp"}


def load(tag):
    return json.load(open(glob.glob(f"results/CHAIN/chain_admit1_order11_n*_top7_contract1_{tag}.json")[0]))


def peak(tag):
    for f in (f"results/CHAIN/LOG_{tag}.stdout.log", f"/tmp/{tag}.log"):
        try:
            for line in open(f):
                if line.startswith("PEAK_RSS_MB"):
                    v = line.split(); return {"peak_rss_mb": float(v[1]), "proc_cpu_s": float(v[5])}
        except FileNotFoundError:
            pass
    return {}


def verdicts(r):
    out = {"strict": set(), "REFUTED": [], "UNVERIFIED_RESOURCE": []}
    for n, s in r["solved"].items():
        j = s.get("judge") or {}
        if "memory" in j:
            out["UNVERIFIED_RESOURCE"].append(n)
        elif j and min(j.values()) == 1.0:
            out["strict"].add(n)
        else:
            out["REFUTED"].append(n)
    return out


tag = lambda m, s: f"{PRE}_{m}_{s}"
dom = lambda n: n.split("_")[0]
res, diag, found, abl, learn, ctrl = {}, Counter(), [], [], {"solved": 0, "cpu": 0.0}, {"solved": 0, "cpu": 0.0}
refuted, unver, mem = [], [], []
for s in STREAMS:
    M, C = load(tag("main", s)), load(tag("ctrl", s))
    VM, VC = verdicts(M), verdicts(C)
    for t_, V in ((tag("main", s), VM), (tag("ctrl", s), VC)):
        refuted += [f"{t_}:{n}" for n in V["REFUTED"]]; unver += [f"{t_}:{n}" for n in V["UNVERIFIED_RESOURCE"]]
        mem.append(peak(t_).get("peak_rss_mb", 0))
    A = M["akd"][0]
    for n, r in A["tasks"].items():
        diag[r["diagnosis"]] += 1
        if r["contract"].get("strict") and not r["time"].get("strict"):
            found.append(f"{s}:{n}")
    ls = [n for n, r in A["learning"].items() if r.get("solved") and n in VM["strict"]]
    learn["solved"] += len(ls); learn["cpu"] += A["learning_cpu"]
    for n, r in A["ablation"].items():
        abl.append({"task": f"{s}:{n}", "solved_without": bool(r.get("strict")), "error": r.get("error"), "uses": r.get("uses_born")})
    CA = C["akd"][0]["tasks"]
    cs = [n for n, r in CA.items() if any(e["solved"] for e in r.get("experiments", [])) and n in VC["strict"]]
    ctrl["solved"] += len(cs); ctrl["cpu"] += sum(e["cpu"] for r in CA.values() for e in r.get("experiments", []))
    res[s] = {"entered": len(A["tasks"]), "learning_solved": ls, "learning_cpu": A["learning_cpu"],
              "control_solved": cs, "born": A.get("born"), "main": peak(tag("main", s)), "ctrl": peak(tag("ctrl", s))}
groups = {GROUP.get(dom(k.split(":")[1]), "?") for k in found}
old, new = load("DQ_acc"), load("DR_acc")
VO, VN = verdicts(old), verdicts(new)
refuted += [f"DR_acc:{n}" for n in VN["REFUTED"]]; unver += [f"DR_acc:{n}" for n in VN["UNVERIFIED_RESOURCE"]]
mem.append(peak("DR_acc").get("peak_rss_mb", 0))
contracts = json.load(open("results/CHAIN/contracts_akd1.json"))
crit = {"2_base_keeps_158": VO["strict"] <= VN["strict"],
        "4_views_found_in_2_semantic_groups": len(groups) >= 2,
        "6_ablation_removes_effect": len(abl) >= 2 and all(not a["solved_without"] and not a["error"] for a in abl),
        "7_cost": learn["solved"] >= ctrl["solved"] and learn["cpu"] < ctrl["cpu"],
        "8_no_refuted": not refuted,
        "8_memory_2GiB": all(m <= 2147 for m in mem),
        "8_contracts": all(c["holds"] for c in contracts)}
out = {"criteria": crit, "answer": "예" if all(crit.values()) else "아니오",
       "diagnoses": dict(diag), "views_found_by_contract_not_by_time": found, "groups": sorted(groups),
       "ablation": abl, "learning": learn, "control": ctrl, "refuted": refuted, "unverified_resource": unver,
       "preservation": {"DQ_acc": len(VO["strict"]), "DR_acc": len(VN["strict"]), "lost": sorted(VO["strict"] - VN["strict"]),
                        "gained": sorted(VN["strict"] - VO["strict"]), **peak("DR_acc"), "attempts": new.get("attempts_total")},
       "streams": res, "max_rss_mb": max(mem)}
json.dump(out, open(sys.argv[1], "w"), indent=1, ensure_ascii=False, default=list)
print(json.dumps({k: out[k] for k in ("criteria", "answer", "diagnoses", "views_found_by_contract_not_by_time", "groups",
                                       "ablation", "learning", "control", "refuted", "unverified_resource", "preservation",
                                       "max_rss_mb")}, indent=1, ensure_ascii=False, default=list))
