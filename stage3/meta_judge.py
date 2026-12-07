"""META-0 verdict against META0_PREREG.md (strict: judge present, no resource failure, all judged examples exact).
usage: python meta_judge.py out.json [PRE] [seeds comma-separated]"""
import sys, json, glob, math
PRE = sys.argv[2] if len(sys.argv) > 2 else "MT"
SEEDS = sys.argv[3].split(",") if len(sys.argv) > 3 else ["s1", "s2"]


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


fam = lambda n: n.split("_")[0]
res, only_macro, chains, abl, cost, refuted, mem, transfer = {}, [], [], [], {"F": 0.0, "M": 0.0}, [], [], {}
for s in SEEDS:
    F, M = load(f"{PRE}_fixed_{s}"), load(f"{PRE}_macro_{s}")
    VF, VM = verdicts(F), verdicts(M)
    for t_, V in ((f"{PRE}_fixed_{s}", VF), (f"{PRE}_macro_{s}", VM)):
        refuted += [f"{t_}:{n}" for n in V["REFUTED"]]; mem.append(peak(t_).get("peak_rss_mb", 0))
    AF, AM = F["akd"][0], M["akd"][0]
    cost["F"] += AF["learning_cpu"]; cost["M"] += AM["learning_cpu"]
    by = lambda V: {f: sum(1 for n in V["strict"] if fam(n) == f) for f in sorted({fam(n) for n in F["solved"]} | {fam(n) for n in M["solved"]})}
    res[s] = {"fixed": by(VF), "macro": by(VM), "fixed_total": len(VF["strict"]), "macro_total": len(VM["strict"]),
              "learning_cpu": {"fixed": AF["learning_cpu"], "macro": AM["learning_cpu"]}, "n_macros": len(AM.get("macros", []))}
    only = sorted(n for n in VM["strict"] - VF["strict"] if fam(n) in ("wrap3", "wrap4"))
    only_macro += [f"{s}:{n}" for n in only]
    macros = AM.get("macros", [])
    mtask = {m["macro"]: m["task"] for m in macros}
    for m in macros:
        if m["built_from_macros"] and m["task"] in VM["strict"] and m["task"] not in VF["strict"]:
            chains.append({"seed": s, "task": m["task"], "macro": m["macro"], "built_from": m["built_from_macros"],
                           "from_tasks": [mtask.get(k) for k in m["built_from_macros"]], "view_length": m["length"]})
    for n, r in AM.get("macro_ablation", {}).items():
        abl.append({"task": f"{s}:{n}", "solved_without": bool(r.get("strict")), "error": r.get("error")})
    for f in ("del", "rasp"):
        transfer[f"{s}:{f}"] = {"fixed": sum(1 for n in VF["strict"] if fam(n) == f), "macro": sum(1 for n in VM["strict"] if fam(n) == f)}
    nodes = [(n, (r.get("goal_views") or {}).get("nodes"), len((r.get("goal_views") or {}).get("solved_view") or []),
              (r.get("goal_views") or {}).get("branching"))
             for n, r in AM["learning"].items() if r.get("solved") and (r.get("goal_views") or {}).get("macros_used")]
    res[s]["macro_solves_nodes_viewlen"] = nodes
ratio = []                                     # uninformed breadth-first search needs at least b^(L-1) nodes to
for s in SEEDS:                                # reach a view of L primitive steps (b = primitive steps at the root)
    for n, nd, L, b in res[s]["macro_solves_nodes_viewlen"]:
        if nd and b and L >= 2:
            ratio.append({"task": f"{s}:{n}", "nodes": nd, "view_length": L, "branching": b, "lower_bound_uninformed": b ** (L - 1),
                          "log10_ratio": round(math.log10(b ** (L - 1) / nd), 2)})
contracts = json.load(open("results/CHAIN/contracts_meta.json"))
crit = {"1_macro_only_solves_on_wrap3_4_ge5": len(only_macro) >= 5,
        "2_discovery_built_on_a_discovery": len(chains) >= 1,
        "3_ablation_removes_80pct": bool(abl) and sum(not a["solved_without"] and not a["error"] for a in abl) >= 0.8 * len(abl),
        "4_learning_cpu_not_higher": cost["M"] <= cost["F"],
        "5_no_refuted": not refuted, "5_memory": all(m <= 2147 for m in mem), "5_contracts": all(c["holds"] for c in contracts)}
out = {"criteria": crit, "answer": "예" if all(crit.values()) else "아니오", "solved_only_with_macros": only_macro,
       "chains": chains, "ablation": abl, "learning_cpu": cost, "transfer_del_rasp": transfer, "per_seed": res,
       "refuted": refuted, "max_rss": max(mem) if mem else None, "discovery_cost": ratio}
json.dump(out, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: out[k] for k in ("criteria", "answer", "solved_only_with_macros", "chains", "learning_cpu", "transfer_del_rasp", "refuted", "max_rss", "discovery_cost")}, indent=1, ensure_ascii=False))
for s in SEEDS:
    print(s, {k: v for k, v in res[s].items() if k != "macro_solves_nodes_viewlen"})
