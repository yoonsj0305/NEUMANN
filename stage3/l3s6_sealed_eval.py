"""SR6 evaluator (evaluator only; same criterion as SR5: kernel domain + audit + 2,000-input falsification).
Evaluates B (SR5 frozen rerun) and arms E1 / E2 / E4, then computes the pre-registered gates G1-G9 and H15."""
import json, os, re, time
from collections import Counter
import loop2, loop3, loop3_suite as S, loop3_ri3 as R3, vkernel as VK, splits
import l3s1_eval as E1, l3s6_axiom as Z

SPEC = {"nat": (0, 100000), "list": (0, 7), "rel": (1, 4)}
MAN = json.load(open("results/L3/FAMILY_MANIFEST.json"))
DEV = [tuple(p) for p in MAN["eval_sealed"]]
splits.guard(DEV, "fe840cacd7330d53", allow_eval=True)
R = "results/L3/sr6_sealed"


def load(arm, dom):
    if arm == "B":
        return {"results": json.load(open(f"results/L3/sr6_sealed/B_{dom}.json")), "invention": {}}
    if arm == "E4" and dom == "rel":
        arm = "E1"                                   # no human constants for rel (contract supplement)
    f = f"{R}/{arm}_{dom}.json"
    return json.load(open(f)) if os.path.exists(f) else None


rows, invent = [], {}
for dom in ("nat", "list", "rel"):
    loop3.set_dom(dom)
    D, desc = VK.domain(dom, SPEC[dom])
    stress = E1.stress_inputs(dom)
    for arm in ("B", "E1", "E2", "E4"):
        d = load(arm, dom)
        if d is None:
            print("missing", arm, dom); continue
        invent[(arm, dom)] = d.get("invention", {})
        for key, r in sorted(d["results"].items()):
            fam, seed = key.split("|")
            ref = S.FAMILIES[dom][fam]
            spec = r["spec"]
            row = {"arm": arm, "domain": dom, "family": fam, "seed": seed, "form": spec["form"] if spec else None,
                   "cpu": r["cpu"], "queries": r["queries"], "n_boundary": r.get("n_boundary"),
                   "constant": spec.get("c") if spec else None, "c_value": spec.get("c_value") if spec else None}
            if spec is None:
                row["outcome"] = "UNKNOWN" if r.get("status") else "UNSOLVED"
            else:
                pred = Z.predictor(spec)
                k = VK.certify_core(D, desc, pred, ref)
                task = S.make_task(loop2.DOM, ref, f"{seed}:{fam}")
                obs = {x for p in ("train", "test", "valid") for x, _ in task[p]}
                aud = [u for u in R3.audit_inputs(dom, seed) if u not in obs]
                aw = sum(pred(u) != ref(u) for u in aud)
                st = VK.certify_core(stress, "stress", pred, ref)
                ok = k["status"] == "VERIFIED_ON_DOMAIN" and aw == 0 and st["status"] == "VERIFIED_ON_DOMAIN"
                row.update(outcome="VERIFIED" if ok else "WRONG", kernel=k["status"], kernel_first=k["first"],
                           audit_wrong=aw, stress=st["status"], spec=spec)
            rows.append(row)
        c = Counter(x["outcome"] for x in rows if x["arm"] == arm and x["domain"] == dom)
        print(arm, dom, dict(c), flush=True)


def cnt(arm, dom=None, out="VERIFIED"):
    return sum(1 for r in rows if r["arm"] == arm and (dom is None or r["domain"] == dom) and r["outcome"] == out)


def vset(arm):
    return {(r["domain"], r["family"], r["seed"]) for r in rows if r["arm"] == arm and r["outcome"] == "VERIFIED"}


# ---- G2 / G9: invented constants checked on the evaluator's kernel domains
const_check = {}
for dom in ("nat", "list", "rel"):
    loop3.set_dom(dom)
    D, _ = VK.domain(dom, SPEC[dom])
    for seed, inv in invent.get(("E2", dom), {}).items():
        for t, v, s in inv["constants"]:
            term = Z.X._lit(t)
            bad = None
            for x in D:
                if Z.X.ev_x(term, x) != (tuple(v) if isinstance(v, list) else v):
                    bad = x; break
            const_check.setdefault(dom, []).append({"seed": seed, "term": t, "value": v, "size": s,
                                                    "total_and_constant_on_domain": bad is None, "first_bad": repr(bad)})

# ---- G4: reuse of an invented constant across families (per domain-seed)
reuse = {}
for r in rows:
    if r["arm"] == "E2" and r["outcome"] == "VERIFIED" and r["constant"]:
        reuse.setdefault((r["domain"], r["seed"], r["constant"]), set()).add(r["family"])
reuse_max = max((len(v) for v in reuse.values()), default=0)

# ---- G8: family names / family-specific rules in the decision code
fam_names = [f for _, f in DEV] + [f for _, f in MAN["eval_sealed"]]
code = "".join(open(f).read() for f in ("l3s6_axiom.py", "l3s5_axiom.py", "l3s4_axiom.py"))
g8_hits = [f for f in fam_names if re.search(r"\b" + re.escape(f) + r"\b", code)]

# ---- H15: SR5 (frozen) nat failures
b_fail = {(r["domain"], r["family"], r["seed"]) for r in rows if r["arm"] == "B" and r["domain"] == "nat" and r["outcome"] != "VERIFIED"}
h15_e2 = len(b_fail & vset("E2")); h15_e1 = len(b_fail & vset("E1"))

nat_consts = [c for c in const_check.get("nat", [])]
other_consts = [c for d in ("list", "rel") for c in const_check.get(d, []) if c["total_and_constant_on_domain"]]
gates = {
    "G1 invention (nat constants >= 1)": all(len(inv["constants"]) >= 1 for inv in invent.get(("E2", "nat"), {}).values()) and bool(invent.get(("E2", "nat"))),
    "G2 definability on kernel domain": bool(nat_consts) and all(c["total_and_constant_on_domain"] for c in nat_consts),
    "G3 boundary recognition (E1 nat WRONG = 0)": cnt("E1", "nat", "WRONG") == 0,
    "G4 reuse (one constant in >= 2 families)": reuse_max >= 2,
    "G5 causal effect (E2 - E1 nat VERIFIED >= 4)": cnt("E2", "nat") - cnt("E1", "nat") >= 4,
    "G6 correctness (E2 nat WRONG = 0)": cnt("E2", "nat", "WRONG") == 0,
    "G7 no regression (B verified subset of E2 verified)": vset("B") <= vset("E2"),
    "G8 no family names in decision code": not g8_hits,
    "G9 invariant concept beyond nat": bool(other_consts),
    "H15 common cause (E2 >= 12 and E1 <= 3 of the B nat failures)": h15_e2 >= 12 and h15_e1 <= 3,
}
summary = {
    "counts": {f"{a}|{d}": dict(Counter(r["outcome"] for r in rows if r["arm"] == a and r["domain"] == d))
               for a in ("B", "E1", "E2", "E4") for d in ("nat", "list", "rel")},
    "totals": {a: dict(Counter(r["outcome"] for r in rows if r["arm"] == a)) for a in ("B", "E1", "E2", "E4")},
    "gates": gates, "h15": {"b_nat_failures": len(b_fail), "verified_E2": h15_e2, "verified_E1": h15_e1},
    "reuse": {"|".join(k): sorted(v) for k, v in reuse.items()}, "g8_hits": g8_hits,
    "constants_checked": const_check,
    "regressions_B_to_E2": sorted(map(list, vset("B") - vset("E2"))),
    "E2_not_E4": sorted(map(list, vset("E2") - vset("E4"))), "E4_not_E2": sorted(map(list, vset("E4") - vset("E2"))),
    "conditional_constants_nat": {s: inv.get("conditional", [])[:8] for s, inv in invent.get(("E2", "nat"), {}).items()},
}
json.dump(rows, open("results/L3/sr6_sealed/evaluation.json", "w"), indent=1, default=str)
json.dump(summary, open("results/L3/sr6_sealed/summary_gates_dev_form.json", "w"), indent=1, default=str)
print(json.dumps({k: summary[k] for k in ("totals", "gates", "h15", "reuse", "g8_hits", "regressions_B_to_E2", "E2_not_E4", "E4_not_E2")}, indent=1, default=str))
