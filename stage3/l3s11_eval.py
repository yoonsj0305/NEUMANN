"""SR11 evaluator: gates K1-K5 (contract) on U0 / U1 (196 attempts) and the two-generation runs (report only)."""
import json, os, re
from collections import Counter
import l3s7_axiom as S7
import loop2, loop3, loop3_suite as S, loop3_ri3 as R3, vkernel as VK, l3s1_eval as E1

SPEC = {"nat": (0, 100000), "list": (0, 7), "rel": (1, 4)}
CACHE = {}


def judge(dom, fam, seed, spec):
    """same criterion as SR5-SR10: kernel domain + audit + 2,000-input falsification"""
    key = (dom, fam, seed, json.dumps(spec, sort_keys=True))
    if key not in CACHE:
        loop3.set_dom(dom)
        D, desc = VK.domain(dom, SPEC[dom]); stress = E1.stress_inputs(dom)
        ref = S.FAMILIES[dom][fam]; pred = S7.predictor(spec)
        k = VK.certify_core(D, desc, pred, ref)
        task = S.make_task(loop2.DOM, ref, f"{seed}:{fam}")
        obs = {x for p in ("train", "test", "valid") for x, _ in task[p]}
        aw = sum(pred(u) != ref(u) for u in R3.audit_inputs(dom, seed) if u not in obs)
        st = VK.certify_core(stress, "stress", pred, ref)
        CACHE[key] = "VERIFIED" if k["status"] == "VERIFIED_ON_DOMAIN" and aw == 0 and st["status"] == "VERIFIED_ON_DOMAIN" else "WRONG"
    return CACHE[key]

R = "results/L3/sr11/runs"
sr8 = {(r["domain"], r["family"], r["seed"]): r for r in json.load(open("results/L3/sr8/evaluation.json")) if r["arm"] == "E"}
sr9 = {}
for d in ("nat", "list", "rel"):
    sr9.update({(d,) + tuple(k.split("|")): v for k, v in json.load(open(f"results/L3/sr9/runs/{'WG' if d == 'rel' else 'W'}_{d}.json"))["results"].items()})
cen = {d: json.load(open(f"results/L3/sr10/census_{d}.json")) for d in ("nat", "list", "rel")}
comp = json.load(open("results/L3/sr10/exploratory_compression.json"))["c1_shorter"]


def same(a, b):
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def outcome(dom, fam, seed, spec):
    if spec is None:
        return "UNSOLVED"
    s9 = sr9[(dom, fam, seed)]["spec"]
    if s9 is not None and same(spec, s9):
        return sr8[(dom, fam, seed)]["outcome"]
    return judge(dom, fam, seed, spec)


rows = []
for arm in ("U0", "U1"):
    for d in ("nat", "list", "rel"):
        f = json.load(open(f"{R}/{arm}_{d}.json"))
        for k, r in f["results"].items():
            fam, seed = k.split("|")
            rows.append({"arm": arm, "domain": d, "family": fam, "seed": seed, "outcome": outcome(d, fam, seed, r["spec"]),
                         "form": r["spec"] and r["spec"]["form"], "stage": r["stage"], "cpu": r["cpu"], "L_T": r["L_T"],
                         "memory_errors": (r.get("cegis") or {}).get("memory_errors", 0),
                         "uses_knowledge": bool(r["spec"] and r["spec"]["form"] == "C1"), "same_as_sr9": same(r["spec"], sr9[(d, fam, seed)]["spec"])})
        rows[-1]["rc_all"] = all(m["rc"] == 0 for m in f["session"].values())


def V(arm):
    return {(r["domain"], r["family"], r["seed"]) for r in rows if r["arm"] == arm and r["outcome"] == "VERIFIED"}


base = {k for k, r in sr8.items() if r["outcome"] == "VERIFIED"}
order = {d: [f for dd, f in S7.PAIRS if dd == d] for d in ("nat", "list", "rel")}
pos = {(d, f): i for d in order for i, f in enumerate(order[d])}
k3 = [(d, F, G) for d, F, G, *_ in comp if pos[(d, G)] < pos[(d, F)]]
byk = {(r["arm"], r["domain"], r["family"], r["seed"]): r for r in rows}
k3_rows = [(d, F, s) for d, F, G in k3 for s in ("dev1", "dev2", "dev3", "dev4")]
k3_rows = sorted(set(k3_rows))
cpu = lambda arm, keys: round(sum(byk[(arm,) + k]["cpu"] for k in keys), 2)
relevantF = {(d, c["F"]) for d in cen for c in cen[d]}
k4_keys = [(r["domain"], r["family"], r["seed"]) for r in rows if r["arm"] == "U0" and (r["domain"], r["family"]) not in relevantF]
src = open("l3s11_axiom.py").read()
names = [f for _, f in S7.PAIRS] + [f for _, f in S7.MAN["disqualified"]]
k2_hits = [n for n in names if re.search(r"\b" + re.escape(n) + r"\b", src)]
forms_old = {"L1", "L2", "L3", "L4x", "L4r", "C1", "C2", "K2", "K4"}
loc = lambda f: sum(1 for l in open(f) if l.strip() and not l.strip().startswith("#"))
gates = {
    "K1 preserve 184 and WRONG 0 (U0, U1)": all(base <= V(a) and not any(r["arm"] == a and r["outcome"] == "WRONG" for r in rows) for a in ("U0", "U1")),
    "K2 no family names, forms subset": not k2_hits and {r["form"] for r in rows if r["form"]} <= forms_old,
    "K3 compressing reuse: U1 CPU < U0 and L_T(U1) <= L_T(U0)": bool(k3_rows) and cpu("U1", k3_rows) < cpu("U0", k3_rows)
        and all((byk[("U1",) + k]["L_T"] or 1e9) <= (byk[("U0",) + k]["L_T"] or 1e9) for k in k3_rows),
    "K4 irrelevant knowledge: U1 CPU <= 1.10 x U0": cpu("U1", k4_keys) <= 1.10 * cpu("U0", k4_keys),
    "K5 memory: MemoryError 0, rc 0": all(r["memory_errors"] == 0 for r in rows),
}
gen = {}
for name, a, b in (("dev->consumed", "G2cons_U1lib", "G2cons_U0"), ("consumed->dev", "G2dev_U1lib", "G2dev_U0")):
    out = {}
    for arm in (a, b):
        cnt, c, kn = Counter(), 0.0, 0
        for d in ("nat", "list", "rel"):
            f = json.load(open(f"{R}/{arm}_{d}.json"))
            for k, r in f["results"].items():
                fam, seed = k.split("|")
                cnt[outcome(d, fam, seed, r["spec"])] += 1; c += r["cpu"]
                kn += bool(r["spec"] and r["spec"]["form"] == "C1" and str(r["spec"].get("concept_family", "")).startswith("lib:"))
        out[arm] = {"outcomes": dict(cnt), "learn_cpu": round(c, 1), "solved_by_library_concept": kn}
    gen[name] = out
summary = {
    "gates": gates, "dev_answer": "예" if all(gates.values()) else "아니오", "final_answer": "미정",
    "totals": {a: dict(Counter(r["outcome"] for r in rows if r["arm"] == a)) for a in ("U0", "U1")},
    "learn_cpu": {"U0": round(sum(r["cpu"] for r in rows if r["arm"] == "U0"), 1), "U1": round(sum(r["cpu"] for r in rows if r["arm"] == "U1"), 1),
                  "SR9": round(sum(v["cpu"] for v in sr9.values()), 1)},
    "by_domain_cpu": {a: {d: round(sum(r["cpu"] for r in rows if r["arm"] == a and r["domain"] == d), 1) for d in ("nat", "list", "rel")} for a in ("U0", "U1")},
    "U1_uses_knowledge": sum(r["uses_knowledge"] for r in rows if r["arm"] == "U1"),
    "U1_knowledge_attempts": sorted((r["domain"], r["family"], r["seed"], r["L_T"], r["cpu"], byk[("U0", r["domain"], r["family"], r["seed"])]["L_T"],
                                     byk[("U0", r["domain"], r["family"], r["seed"])]["cpu"]) for r in rows if r["arm"] == "U1" and r["uses_knowledge"]),
    "K3": {"pairs": k3, "attempts": len(k3_rows), "cpu_U0": cpu("U0", k3_rows), "cpu_U1": cpu("U1", k3_rows)},
    "K4": {"attempts": len(k4_keys), "cpu_U0": cpu("U0", k4_keys), "cpu_U1": cpu("U1", k4_keys)},
    "same_laws_as_SR9": {a: sum(r["same_as_sr9"] for r in rows if r["arm"] == a) for a in ("U0", "U1")},
    "k2_hits": k2_hits, "loc_l3s11": loc("l3s11_axiom.py"),
    "generations": gen,
    "slowest": {a: sorted(((r["cpu"], r["domain"], r["family"], r["seed"]) for r in rows if r["arm"] == a), reverse=True)[:6] for a in ("U0", "U1")},
}
json.dump(rows, open("results/L3/sr11/evaluation.json", "w"), indent=1, default=str)
json.dump(summary, open("results/L3/sr11/summary.json", "w"), indent=1, default=str, ensure_ascii=False)
print(json.dumps(summary, indent=1, default=str, ensure_ascii=False))
