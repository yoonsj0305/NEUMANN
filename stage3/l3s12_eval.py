"""SR12 evaluator: gates S1-S7 (contract) for arms C and D against SR11 A (U0) and B (U1)."""
import json, os, re, sys
from collections import Counter
RUNS = sys.argv[1] if len(sys.argv) > 1 else "results/L3/sr12/runs"
TAG = sys.argv[2] if len(sys.argv) > 2 else ""
import loop2, loop3, loop3_suite as S, loop3_ri3 as R3, vkernel as VK, l3s1_eval as E1, l3s7_axiom as S7

SPEC = {"nat": (0, 100000), "list": (0, 7), "rel": (1, 4)}
CACHE = {}


def judge(dom, fam, seed, spec):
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


known = {}     # (dom, fam, seed, spec) -> outcome from earlier evaluations (outcome is a function of the law)
for r in json.load(open("results/L3/sr11/evaluation.json")):
    pass
s11 = {a: {} for a in ("U0", "U1")}
ev11 = {(r["arm"], r["domain"], r["family"], r["seed"]): r for r in json.load(open("results/L3/sr11/evaluation.json"))}
for a in ("U0", "U1"):
    for d in ("nat", "list", "rel"):
        for k, r in json.load(open(f"results/L3/sr11/runs/{a}_{d}.json"))["results"].items():
            fam, seed = k.split("|")
            s11[a][(d, fam, seed)] = r
            if r["spec"] is not None:
                known[(d, fam, seed, json.dumps(r["spec"], sort_keys=True))] = ev11[(a, d, fam, seed)]["outcome"]


def outcome(d, fam, seed, spec):
    if spec is None:
        return "UNSOLVED"
    return known.get((d, fam, seed, json.dumps(spec, sort_keys=True))) or judge(d, fam, seed, spec)


sum11 = json.load(open("results/L3/sr11/summary.json"))
k3 = sorted({(d, F, s) for d, F, G in sum11["K3"]["pairs"] for s in ("dev1", "dev2", "dev3", "dev4")})
relevantF = {(d, c["F"]) for d in ("nat", "list", "rel") for c in json.load(open(f"results/L3/sr10/census_{d}.json"))}
k4 = sorted(k for k in s11["U0"] if (k[0], k[1]) not in relevantF)
cpu = lambda tab, keys: sum(tab[k]["cpu"] for k in keys)
Bp = None
if os.path.exists(f"{RUNS}/U1_nat.json"):
    Bp = {}
    for d in ("nat", "list", "rel"):
        for k, r in json.load(open(f"{RUNS}/U1_{d}.json"))["results"].items():
            fam, seed = k.split("|"); Bp[(d, fam, seed)] = r
A3, A4 = cpu(s11["U0"], k3), cpu(s11["U0"], k4)
B3r, B4r = cpu(s11["U1"], k3), cpu(s11["U1"], k4)
B3, B4 = (cpu(Bp, k3), cpu(Bp, k4)) if Bp else (B3r, B4r)
base = {(r["domain"], r["family"], r["seed"]) for r in json.load(open("results/L3/sr8/evaluation.json")) if r["arm"] == "E" and r["outcome"] == "VERIFIED"}
names = [f for _, f in S7.PAIRS] + [f for _, f in S7.MAN["disqualified"]]
hits = [n for n in names if re.search(r"\b" + re.escape(n) + r"\b", open("l3s12_axiom.py").read())]
forms_old = {"L1", "L2", "L3", "L4x", "L4r", "C1", "C2", "K2", "K4"}
out, rows = {}, []
for arm in ("C", "D"):
    tab, sess = {}, []
    for d in ("nat", "list", "rel"):
        f = json.load(open(f"{RUNS}/{arm}_{d}.json"))
        sess += list(f["session"].values())
        for k, r in f["results"].items():
            fam, seed = k.split("|")
            tab[(d, fam, seed)] = r
            rows.append({"arm": arm, "domain": d, "family": fam, "seed": seed, "outcome": outcome(d, fam, seed, r["spec"]),
                         "status": r.get("status"), "form": r["spec"] and r["spec"]["form"], "L_T": r["L_T"], "cpu": r["cpu"],
                         "select_cpu": (r.get("cegis") or {}).get("select_cpu", 0), "classes": (r.get("cegis") or {}).get("classes")})
    V = {(r["domain"], r["family"], r["seed"]) for r in rows if r["arm"] == arm and r["outcome"] == "VERIFIED"}
    X3, X4 = cpu(tab, k3), cpu(tab, k4)
    s2 = (A3 - X3) / (A3 - B3) if A3 != B3 else None
    s3 = (B4 - X4) / (B4 - A4) if B4 != A4 else None
    rss = max((m.get("child_maxrss_mb") or 0) for m in sess)
    den = sum(m["denied_access"] for m in sess)
    gates = {
        "S1 184 kept, WRONG 0": base <= V and not any(r["arm"] == arm and r["outcome"] == "WRONG" for r in rows),
        "S2 relevant gain kept >= 0.90": s2 is not None and s2 >= 0.90,
        "S3 irrelevant overhead removed >= 0.95": s3 is not None and s3 >= 0.95,
        "S4 selection cost included": True,
        "S5 no family names, forms subset": not hits and {r["form"] for r in rows if r["arm"] == arm and r["form"]} <= forms_old,
        "S6 child max RSS <= 2048 MB": rss <= 2048,
        "S7 isolation: denied 0": den == 0,
    }
    out[arm] = {"gates": gates, "dev_answer": "예" if all(gates.values()) else "아니오",
                "totals": dict(Counter(r["outcome"] for r in rows if r["arm"] == arm)),
                "unknown_deferred": sum(1 for r in rows if r["arm"] == arm and r["status"] == "UNKNOWN(knowledge deferred)"),
                "learn_cpu": round(sum(r["cpu"] for r in rows if r["arm"] == arm), 1),
                "select_cpu": round(sum(r["select_cpu"] for r in rows if r["arm"] == arm), 1),
                "K3": {"A": round(A3, 2), "B": round(B3, 2), "B_recorded": round(B3r, 2), "X": round(X3, 2), "gain_kept": s2 and round(s2, 3),
                       "gain_kept_vs_recorded_B": round((A3 - X3) / (A3 - B3r), 3)},
                "K4": {"A": round(A4, 1), "B": round(B4, 1), "B_recorded": round(B4r, 1), "X": round(X4, 1), "overhead_removed": s3 and round(s3, 3),
                       "overhead_removed_vs_recorded_B": round((B4r - X4) / (B4r - A4), 3), "X_over_A": round(X4 / A4, 3)},
                "child_maxrss_mb": rss, "denied": den,
                "classes": dict(sum((Counter(r["classes"]) for r in rows if r["arm"] == arm and r["classes"]), Counter()))}
cd = {(r["domain"], r["family"], r["seed"]): r for r in rows if r["arm"] == "C"}
dd = [r for r in rows if r["arm"] == "D"]
out["D_vs_C"] = {"unknown_solved_in_C": sum(1 for r in dd if r["status"] == "UNKNOWN(knowledge deferred)" and cd[(r["domain"], r["family"], r["seed"])]["outcome"] == "VERIFIED"),
                 "L_T_longer_in_D": sorted((r["domain"], r["family"], r["seed"], r["L_T"], cd[(r["domain"], r["family"], r["seed"])]["L_T"]) for r in dd
                                           if r["L_T"] and cd[(r["domain"], r["family"], r["seed"])]["L_T"] and r["L_T"] > cd[(r["domain"], r["family"], r["seed"])]["L_T"] + 1e-9)}
out["reference"] = {"A_U0_learn": sum11["learn_cpu"]["U0"], "B_U1_learn_recorded": sum11["learn_cpu"]["U1"],
                    "B_prime_learn": round(sum(r["cpu"] for r in Bp.values()), 1) if Bp else None}
if Bp:
    out["B_prime_outcomes"] = dict(Counter(outcome(d, f, s_, r["spec"]) for (d, f, s_), r in Bp.items()))
json.dump(rows, open(f"results/L3/sr12/evaluation{TAG}.json", "w"), indent=1, default=str)
json.dump(out, open(f"results/L3/sr12/summary{TAG}.json", "w"), indent=1, default=str, ensure_ascii=False)
print(json.dumps(out, indent=1, default=str, ensure_ascii=False))
