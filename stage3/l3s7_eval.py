"""SR7 evaluator (same criterion as SR5/SR6: kernel domain + audit + 2,000-input falsification) for arms A (recorded
SR6 E2), B, C, D on the 49 families, and the pre-registered gates P1-P9."""
import json, os, re, time
from collections import Counter
import loop2, loop3, loop3_suite as S, loop3_ri3 as R3, vkernel as VK, splits
import l3s1_eval as E1, l3s7_axiom as S7

SPEC = {"nat": (0, 100000), "list": (0, 7), "rel": (1, 4)}
splits.guard(S7.PAIRS, S7.HASH, allow_eval=True)
DEVSET = {tuple(p) for p in S7.MAN["dev"]}


def load(arm, dom):
    if arm == "A":
        a = json.load(open(f"results/L3/sr6/runs/E2_{dom}.json"))["results"]
        a.update(json.load(open(f"results/L3/sr6_sealed/E2_{dom}.json"))["results"])
        return a
    return json.load(open(f"results/L3/sr7/runs/{arm}_{dom}.json"))["results"]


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
                if fam == "count_mod4" and arm in ("C", "D"):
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
    json.dump(rows, open(f"results/L3/sr7/eval_rows_{MODE}_{sys.argv[2]}.json", "w"), default=str)
    raise SystemExit
for a in "ABCD":
    for d in ("nat", "list", "rel"):
        rows += json.load(open(f"results/L3/sr7/eval_rows_{a}_{d}.json"))


def vset(arm):
    return {(r["domain"], r["family"], r["seed"]) for r in rows if r["arm"] == arm and r["outcome"] == "VERIFIED"}


def cnt(arm, out="VERIFIED", **kw):
    return sum(1 for r in rows if r["arm"] == arm and r["outcome"] == out and all(r[k] == v for k, v in kw.items()))


cm = [r for r in rows if r["arm"] == "D" and r["family"] == "count_mod4"]
p4 = bool(cm) and all(r.get("invariances") is not None and set(r["invariances"]) == set(r.get("true_invariances_kernel", ["?"]))
                      and set(r.get("true_invariances_kernel", [])) <= set(r.get("law_invariances_kernel", [])) for r in cm)
rec_d = [r for r in rows if r["arm"] == "D" and r["form"] in ("L3", "L4r", "R") and r["outcome"] != "UNSOLVED"]
p7 = all(r["h_class"] == "progressive" and r.get("kernel_counts", {}).get("CAND_FAIL", 1) == 0 for r in rec_d)
names = [f for _, f in S7.PAIRS] + [f for _, f in S7.MAN["disqualified"]]
src = open("l3s7_axiom.py").read()
p6_hits = [f for f in names if re.search(r"\b" + re.escape(f) + r"\b", src)]
gates = {
    "P1 count_mod4 D 4/4 VERIFIED": cnt("D", family="count_mod4") == 4,
    "P2 no regression A -> D": vset("A") <= vset("D"),
    "P3 D WRONG = 0": cnt("D", "WRONG") == 0,
    "P4 partial invariance (count_mod4)": p4,
    "P5 D - B VERIFIED >= 1": len(vset("D")) - len(vset("B")) >= 1,
    "P6 no family names in l3s7_axiom.py": not p6_hits,
    "P7 recursion progressive + no CAND_FAIL": p7,
}
cost = {a: {"learn_cpu": round(sum(r["cpu_learn"] for r in rows if r["arm"] == a)),
            "predict_cpu_on_kernel_domains": round(sum(r.get("cpu_predict_domain", 0) for r in rows if r["arm"] == a), 1),
            "verify_cpu": round(sum(r.get("cpu_verify", 0) for r in rows if r["arm"] == a))} for a in "ABCD"}
summary = {
    "totals": {a: dict(Counter(r["outcome"] for r in rows if r["arm"] == a)) for a in "ABCD"},
    "by_set": {a: {s: dict(Counter(r["outcome"] for r in rows if r["arm"] == a and r["set"] == s)) for s in ("dev", "consumed23")} for a in "ABCD"},
    "by_domain": {a: {d: dict(Counter(r["outcome"] for r in rows if r["arm"] == a and r["domain"] == d)) for d in ("nat", "list", "rel")} for a in "ABCD"},
    "gates": gates, "dev_answer": "예" if all(gates.values()) else "아니오", "final_answer": "미정 (P8: new sealed set)",
    "p6_hits": p6_hits, "count_mod4": [{k: r.get(k) for k in ("arm", "seed", "outcome", "form", "h", "spec", "invariances", "true_invariances_kernel", "law_invariances_kernel", "L_T", "L_D")} for r in rows if r["family"] == "count_mod4"],
    "recursive_D": [(r["domain"], r["family"], r["seed"], r["form"], r["h"], r["h_class"], r["outcome"]) for r in rec_d],
    "regressions_A_to_D": sorted(map(list, vset("A") - vset("D"))), "gained_D_over_A": sorted(map(list, vset("D") - vset("A"))),
    "D_not_B": sorted(map(list, vset("D") - vset("B"))), "B_not_D": sorted(map(list, vset("B") - vset("D"))),
    "C_not_A": sorted(map(list, vset("C") - vset("A"))), "A_not_C": sorted(map(list, vset("A") - vset("C"))),
    "wrong": {a: sorted((r["domain"], r["family"], r["seed"], r["form"], r.get("h")) for r in rows if r["arm"] == a and r["outcome"] == "WRONG") for a in "ABCD"},
    "cost": cost,
}
json.dump(rows, open("results/L3/sr7/evaluation.json", "w"), indent=1, default=str)
json.dump(summary, open("results/L3/sr7/summary.json", "w"), indent=1, default=str, ensure_ascii=False)
print(json.dumps({k: summary[k] for k in ("totals", "by_set", "gates", "dev_answer", "regressions_A_to_D", "gained_D_over_A", "D_not_B", "B_not_D", "C_not_A", "A_not_C", "wrong", "cost")}, indent=1, default=str, ensure_ascii=False))
