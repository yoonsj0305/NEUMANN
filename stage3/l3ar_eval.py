"""AR1 gates (contract results/L3/L3_AR1_CONTRACT.md)."""
import hashlib, json, os, re
from collections import Counter
import l3s7_axiom as S7, l3s15_judge as J

R = "results/L3/ar1/runs"


def rows(s, a):
    p = f"{R}/{s}_{a}.json"
    return json.load(open(p)) if os.path.exists(p) else None


def tab(rs):
    return dict(Counter(r["verdict"] for r in rs)) if rs else None


out = {"tables": {}}
for s in ("eval1", "probe", "attention", "memory", "D1", "D2"):
    out["tables"][s] = {a: tab(rows(s, a)) for a in ("FULL", "NOREV", "MEMOFF", "FROZEN", "STD")}
# G1
frozen = "/home/claude/neumann/deploy/neumann_worker_eval1"
man = json.load(open(f"{frozen}/DEPLOYMENT.json"))
actual = {p: hashlib.sha256(open(f"{frozen}/{p}", "rb").read()).hexdigest() for p in sorted(os.listdir(frozen)) if p.endswith(".py")}
g1a = man["files"] == actual and hashlib.sha256(json.dumps(actual, sort_keys=True).encode()).hexdigest() == "954266dfcb5647c05392c63f0284a295e546649af79ae789e92215b5bb84cf66"
lost, wrongP = [], []
for s in ("eval1", "probe", "attention", "memory"):
    F = {r["name"]: r["verdict"] for r in rows(s, "FULL")}
    Z = {r["name"]: r["verdict"] for r in rows(s, "FROZEN")}
    lost += [f"{s}:{n}" for n, v in Z.items() if v == "VERIFIED" and F.get(n) != "VERIFIED"]
    wrongP += [f"{s}:{n}" for n, v in F.items() if v == "WRONG"]
base = {(r["domain"], r["family"], r["seed"]) for r in json.load(open("results/L3/sr8/evaluation.json")) if r["arm"] == "E" and r["outcome"] == "VERIFIED"}
dev = {}
for d in ("nat", "list", "rel"):
    p = f"{R}/dev196_LVYU_{d}.json"
    if os.path.exists(p):
        for k, r in json.load(open(p))["results"].items():
            f, sd = k.split("|"); dev[(d, f, sd)] = J.judge(d, f, sd, r["spec"])
g1c = {"verified": sum(v == "VERIFIED" for v in dev.values()), "base_kept": base <= {k for k, v in dev.items() if v == "VERIFIED"},
       "wrong": sum(v == "WRONG" for v in dev.values()), "n": len(dev)}
out["G1"] = {"a_frozen_hash": g1a, "b_lost_vs_frozen": lost, "b_wrong_full": wrongP, "c_dev196": g1c,
             "yes": g1a and not lost and not wrongP and g1c["n"] == 196 and g1c["base_kept"] and g1c["wrong"] == 0}
# G2
pf = {r["name"]: r for r in rows("probe", "FULL")}
mf = {r["name"]: r for r in rows("memory", "FULL")}
ef = {r["name"]: r for r in rows("eval1", "FULL")}
g2 = {"g2b": pf["g2b"]["verdict"], "g2b_refuted_by_rival": any(c["refuted"] for c in pf["g2b"]["critique"]),
      "g3b": pf["g3b"]["verdict"], "memory_nat2": mf["nat2"]["verdict"],
      "eval1_nat": {n: ef[n]["verdict"] for n in ("half_square_plus_three_n", "square_plus_double_plus_four", "triple_plus_seven")}}
g2["yes"] = (g2["g2b"] != "WRONG" and g2["g2b_refuted_by_rival"] and g2["g3b"] != "WRONG" and g2["memory_nat2"] == "VERIFIED"
             and all(v != "WRONG" for v in g2["eval1_nat"].values()))
out["G2"] = g2
# G3
g3 = {}
for s in ("D1", "D2"):
    F, N, M = rows(s, "FULL"), rows(s, "NOREV"), rows(s, "MEMOFF")
    v23 = lambda rs: sum(r["verdict"] == "VERIFIED" for r in rs if r["generation"] >= 2)
    revs = [r for r in F if r.get("revision")]
    acc = []
    for r in revs:
        acc.append(r["revision"]["kind"])
    att = [r for r in F if r["verdict"] not in ("UNSUPPORTED",)]
    g3[s] = {"revisions": len(revs), "kinds": acc, "full_v23": v23(F), "norev_v23": v23(N), "memoff_v23": v23(M),
             "wrong_full": sum(r["verdict"] == "WRONG" for r in F), "attempted": len(att),
             "gen1": dict(Counter(r["verdict"] for r in F if r["generation"] == 1))}
    g3[s]["yes"] = (len(revs) >= 1 and v23(F) - v23(N) >= 2 and v23(F) - v23(M) >= 2
                    and g3[s]["wrong_full"] <= 0.05 * len(att))
out["G3"] = g3
# G4
allr = [r for s in ("eval1", "probe", "attention", "memory", "D1", "D2") for a in ("FULL", "NOREV", "MEMOFF") for r in (rows(s, a) or [])]
out["G4"] = {"max_task_cpu": max((r["worker_task_cpu"] or 0) for r in allr), "max_process_cpu": max(r["process_cpu"] for r in allr),
             "budget_hits": sum(r["cpu_budget_hit"] for r in allr), "defects": sum(r["verdict"] == "DEFECT" for r in allr),
             "cpu_full_by_set": {s: round(sum(r["process_cpu"] for r in rows(s, "FULL")), 1) for s in ("eval1", "probe", "attention", "memory", "D1", "D2")},
             "cpu_frozen_by_set": {s: round(sum(r["process_cpu"] for r in rows(s, "FROZEN")), 1) for s in ("eval1", "probe", "attention", "memory", "D1", "D2")},
             "cpu_std_by_set": {s: round(sum(r["process_cpu"] for r in (rows(s, "STD") or [])), 1) for s in ("eval1", "probe", "attention", "memory", "D1", "D2")},
             "queries_full": {s: sum(r["queries"] for r in rows(s, "FULL")) for s in ("eval1", "probe", "attention", "memory", "D1", "D2")}}
out["G4"]["yes"] = out["G4"]["max_process_cpu"] <= 25 and out["G4"]["defects"] == 0
# G6
src = open("l3ar_axiom.py").read()
names = [f for _, f in S7.PAIRS] + [f for _, f in S7.MAN["disqualified"]]
out["G6"] = {"neighbours_in_rival_path": "neighbours" in src.split("def rivals_critique")[1].split("def _out")[0],
             "family_names": [n for n in names if re.search(r"\b" + re.escape(n) + r"\b", src)],
             "deferred_status_full": sum((r["status"] or "").startswith("UNKNOWN(knowledge deferred)") for r in allr)}
out["G6"]["yes"] = not out["G6"]["neighbours_in_rival_path"] and not out["G6"]["family_names"] and out["G6"]["deferred_status_full"] == 0
out["answer_yes"] = all(out[g]["yes"] for g in ("G1", "G2", "G4", "G6")) and all(v["yes"] for v in out["G3"].values())
json.dump(out, open("results/L3/ar1/summary.json", "w"), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
