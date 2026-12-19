"""SR8 evaluator (same criterion as SR5-SR7: kernel domain + audit + 2,000-input falsification) for arms D7 (recorded
SR7 D), E, EnoQ, EnoM on the 49 families, and the pre-registered gates Q1-Q7. Worker: ARM DOM; then: merge."""
import json, os, re, time
from collections import Counter
import loop2, loop3, loop3_suite as S, loop3_ri3 as R3, vkernel as VK, splits
import l3s1_eval as E1, l3s7_axiom as S7

SPEC = {"nat": (0, 100000), "list": (0, 7), "rel": (1, 4)}
splits.guard(S7.PAIRS, S7.HASH, allow_eval=True)
DEVSET = {tuple(p) for p in S7.MAN["dev"]}


def load(arm, dom):
    if arm == "D7":
        return json.load(open(f"results/L3/sr7/runs/D_{dom}.json"))["results"]
    return json.load(open(f"results/L3/sr8/runs/{arm}_{dom}.json"))["results"]


import sys
MODE = sys.argv[1] if len(sys.argv) > 1 else "merge"
rows = []
for dom in (("nat", "list", "rel") if MODE != "merge" else ()):
    if dom != sys.argv[2]:
        continue
    loop3.set_dom(dom)
    D, desc = VK.domain(dom, SPEC[dom])
    stress = E1.stress_inputs(dom)
    for arm in (MODE,):
        res = load(arm, dom)
        for key, r in sorted(res.items()):
            fam, seed = key.split("|")
            ref = S.FAMILIES[dom][fam]
            spec = r["spec"]
            row = {"arm": arm, "domain": dom, "family": fam, "seed": seed, "set": "dev" if (dom, fam) in DEVSET else "consumed23",
                   "form": spec["form"] if spec else None, "h": spec.get("h") if spec else None, "stage": r.get("stage"),
                   "cpu_learn": r["cpu"], "L_T": r.get("L_T"), "L_D": r.get("L_D"),
                   "h_class": (r.get("dynamics") or {}).get(spec.get("h")) if spec and spec.get("h") else None,
                   "invariances": r.get("invariances")}
            if spec is None:
                row["outcome"] = "UNKNOWN" if r.get("status") else "UNSOLVED"
            else:
                pred = S7.predictor(spec)
                t0 = time.process_time()
                for x in D:
                    pred(x)
                row["cpu_predict_domain"] = round(time.process_time() - t0, 2)
                t0 = time.process_time()
                k = VK.certify_core(D, desc, pred, ref)
                task = S.make_task(loop2.DOM, ref, f"{seed}:{fam}")
                obs = {x for p in ("train", "test", "valid") for x, _ in task[p]}
                aud = [u for u in R3.audit_inputs(dom, seed) if u not in obs]
                aw = sum(pred(u) != ref(u) for u in aud)
                st = VK.certify_core(stress, "stress", pred, ref)
                ok = k["status"] == "VERIFIED_ON_DOMAIN" and aw == 0 and st["status"] == "VERIFIED_ON_DOMAIN"
                row.update(outcome="VERIFIED" if ok else "WRONG", kernel=k["status"], kernel_counts=k["counts"],
                           kernel_first=k["first"], audit_wrong=aw, stress=st["status"],
                           cpu_verify=round(time.process_time() - t0, 1), spec=spec)
                if False:
                    true_G, law_G = [], []
                    for g, gf in loop2.UNARY.items():
                        moved, ok_ref, ok_law = False, True, True
                        for u in D:
                            w = gf(u)
                            if w is None:
                                continue
                            moved |= w != u
                            ok_ref &= ref(w) == ref(u)
                            ok_law &= pred(w) == pred(u)
                        if moved and ok_ref:
                            true_G.append(g)
                        if moved and ok_law:
                            law_G.append(g)
                    row["true_invariances_kernel"] = true_G; row["law_invariances_kernel"] = law_G
            rows.append(row)
        print(arm, dom, dict(Counter(x["outcome"] for x in rows if x["arm"] == arm and x["domain"] == dom)), flush=True)


if MODE != "merge":
    json.dump(rows, open(f"results/L3/sr8/eval_rows_{MODE}_{sys.argv[2]}.json", "w"), default=str)
    raise SystemExit
for a in ("D7", "E", "EnoQ", "EnoM"):
    for d in ("nat", "list", "rel"):
        f = f"results/L3/sr8/eval_rows_{a}_{d}.json"
        if os.path.exists(f):           # EnoQ list crashed (MemoryError at process level): no rows
            rows += json.load(open(f))


def vset(arm):
    return {(r["domain"], r["family"], r["seed"]) for r in rows if r["arm"] == arm and r["outcome"] == "VERIFIED"}


def cnt(arm, out="VERIFIED", **kw):
    return sum(1 for r in rows if r["arm"] == arm and r["outcome"] == out and all(r[k] == v for k, v in kw.items()))


ARMS = ("D7", "E", "EnoQ", "EnoM")
import glob
sup = {}
for f in glob.glob("results/L3/sr8/runs/*.sup.json"):
    d = json.load(open(f)); sup[os.path.basename(f)[:-9]] = {"maxrss_mb": d.get("maxrss_mb"), "returncode": d.get("returncode"), "cpu": d.get("cpu")}
mem_err = {}
for a in ("E", "EnoQ", "EnoM"):
    mem_err[a] = sum((r.get("cegis") or {}).get("memory_errors", 0) for d in ("nat", "list", "rel")
                     if os.path.exists(f"results/L3/sr8/runs/{a}_{d}.json") for r in load(a, d).values())


def loc(f):
    return sum(1 for l in open(f) if l.strip() and not l.strip().startswith("#"))


forms7 = {"L1", "L2", "L3", "L4x", "L4r", "C1", "C2", "K2", "K4", "R"}
formsE = {r["form"] for r in rows if r["arm"] == "E" and r["form"]}
life = {a: round(sum(r["cpu_learn"] + r.get("cpu_verify", 0) for r in rows if r["arm"] == a)) for a in ARMS}
cm = [r for r in rows if r["arm"] == "E" and r["family"] == "collapse_runs"]
gates = {
    "Q1 preserve D7 verified": vset("D7") <= vset("E"),
    "Q2 E WRONG = 0": cnt("E", "WRONG") == 0,
    "Q3 E no MemoryError / UNKNOWN, rc 0": mem_err["E"] == 0 and cnt("E", "UNKNOWN") == 0 and all(v["returncode"] == 0 for k, v in sup.items() if k.startswith("E_")),
    "Q4 collapse_runs 4/4 in SR7 forms": len(cm) == 4 and all(r["outcome"] == "VERIFIED" and r["form"] in forms7 for r in cm),
    "Q5 max learn CPU per attempt <= 24": max(r["cpu_learn"] for r in rows if r["arm"] == "E") <= 24,
    "Q6 lifecycle E <= D7/10": life["E"] <= life["D7"] / 10,
    "Q7 forms subset and LOC(l3s8) <= LOC(l3s7)": formsE <= forms7 and loc("l3s8_axiom.py") <= loc("l3s7_axiom.py"),
}
cost = {a: {"learn_cpu": round(sum(r["cpu_learn"] for r in rows if r["arm"] == a)),
            "verify_cpu": round(sum(r.get("cpu_verify", 0) for r in rows if r["arm"] == a)), "lifecycle": life[a],
            "max_learn_per_attempt": max(r["cpu_learn"] for r in rows if r["arm"] == a)} for a in ARMS}
summary = {
    "totals": {a: dict(Counter(r["outcome"] for r in rows if r["arm"] == a)) for a in ARMS},
    "by_domain": {a: {d: dict(Counter(r["outcome"] for r in rows if r["arm"] == a and r["domain"] == d)) for d in ("nat", "list", "rel")} for a in ARMS},
    "gates": gates, "dev_answer": "예" if all(gates.values()) else "아니오", "final_answer": "미정 (sealed set pending)",
    "memory_errors": mem_err, "supervisor": sup, "loc": {"l3s7_axiom.py": loc("l3s7_axiom.py"), "l3s8_axiom.py": loc("l3s8_axiom.py")},
    "forms_E": sorted(formsE), "cost": cost, "lifecycle_ratio_E_over_D7": round(life["E"] / life["D7"], 4),
    "gained_E_over_D7": sorted(map(list, vset("E") - vset("D7"))), "lost_E_vs_D7": sorted(map(list, vset("D7") - vset("E"))),
    "wrong": {a: sorted((r["domain"], r["family"], r["seed"], r["form"], r.get("h")) for r in rows if r["arm"] == a and r["outcome"] == "WRONG") for a in ARMS},
    "not_verified_E": sorted((r["domain"], r["family"], r["seed"], r["outcome"]) for r in rows if r["arm"] == "E" and r["outcome"] != "VERIFIED"),
    "slowest_E": sorted(((r["cpu_learn"], r["domain"], r["family"], r["seed"]) for r in rows if r["arm"] == "E"), reverse=True)[:10],
}
json.dump(rows, open("results/L3/sr8/evaluation.json", "w"), indent=1, default=str)
json.dump(summary, open("results/L3/sr8/summary.json", "w"), indent=1, default=str, ensure_ascii=False)
print(json.dumps({k: summary[k] for k in ("totals", "gates", "dev_answer", "memory_errors", "loc", "cost", "lifecycle_ratio_E_over_D7", "gained_E_over_D7", "lost_E_vs_D7", "wrong", "not_verified_E", "slowest_E")}, indent=1, default=str, ensure_ascii=False))
