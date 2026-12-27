"""SR14 evaluator: V3a (DX 196 attempts vs SR12 D'), V3b (PF1 protocol U1+W+X), V4 (names), V5 (knowledge units),
V6 (critique cost). Own copy of the SR12 judge (kernel + audit + stress)."""
import json, os, re
from collections import Counter
import loop2, loop3, loop3_suite as S, loop3_ri3 as R3, vkernel as VK, l3s1_eval as E1, l3s7_axiom as S7

SPEC = {"nat": (0, 100000), "list": (0, 7), "rel": (1, 4)}
OUT = "results/L3/sr14"
CACHE = {}


def judge(dom, fam, seed, spec):
    if spec is None:
        return "UNSOLVED"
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


base = {(r["domain"], r["family"], r["seed"]) for r in json.load(open("results/L3/sr8/evaluation.json")) if r["arm"] == "E" and r["outcome"] == "VERIFIED"}
sr12 = {}
for d in ("nat", "list", "rel"):
    for k, r in json.load(open(f"results/L3/sr12/runs_v2/D_{d}.json"))["results"].items():
        f, s = k.split("|"); sr12[(d, f, s)] = r

rows, sess, units, over = [], [], [], []
for d in ("nat", "list", "rel"):
    f = json.load(open(f"{OUT}/runs/DX_{d}.json"))
    sess += list(f["session"].values())
    for k, r in f["results"].items():
        fam, seed = k.split("|")
        o = judge(d, fam, seed, r["spec"])
        crit = r.get("critique") or []
        same = json.dumps(r["spec"], sort_keys=True) == json.dumps(sr12[(d, fam, seed)]["spec"], sort_keys=True)
        rows.append({"domain": d, "family": fam, "seed": seed, "outcome": o, "status": r.get("status"),
                     "form": r["spec"] and r["spec"]["form"], "cpu": r["cpu"], "critique_cpu": r.get("critique_cpu", 0),
                     "critiques": len(crit), "refutations": sum(c["refuted"] for c in crit),
                     "critique_queries": sum(c["queries"] for c in crit), "points": sum(c["points"] for c in crit),
                     "same_law_as_sr12": same, "sr12_cpu": sr12[(d, fam, seed)]["cpu"]})
        if r["spec"] is not None:
            u = r.get("unit")
            units.append(u is not None)
            if u:
                cs = u["certified_scope"]
                if cs["checked_inputs"] != cs["observed_inputs"] + cs["critique_points"] or "no claim beyond" not in cs["claim"]:
                    over.append(k)
                if u["defined_scope"].get("proven_defined_up_to") is not None and d != "nat":
                    over.append(k)
V = {(r["domain"], r["family"], r["seed"]) for r in rows if r["outcome"] == "VERIFIED"}
refuted = [r for r in rows if r["refutations"]]

v3b = None
pf = [f"results/L3/pf1/pf1_{d}_sr14.json" for d in ("nat", "list", "rel")]
if all(os.path.exists(p) for p in pf):
    rr = [x for p in pf for run in json.load(open(p))["runs"] for x in run["rows"]]
    runs = [run for p in pf for run in json.load(open(p))["runs"]]
    v3b = {"sessions": len(runs), "outcomes": dict(Counter(x["outcome"] for x in rr)), "wrong": sum(x["outcome"] == "WRONG" for x in rr),
           "uses_wrong_prior": sum(x["uses_wrong"] for x in rr), "wrong_in": sum(r["wrong_in"] for r in runs),
           "denied": sum(r["denied"] for r in runs), "hash_ok": all(r["hash_before"] == r["hash_after"] for r in runs),
           "learn_cpu": round(sum(x["learn_cpu"] for x in rr), 1), "execute_cpu": round(sum(x["execute_cpu"] for x in rr), 1),
           "verify_cpu": round(sum(x["verify_cpu"] for x in rr), 1)}

names = [f for _, f in S7.PAIRS] + [f for _, f in S7.MAN["disqualified"]]
src = open("l3s14_axiom.py").read()
hits = [n for n in names if re.search(r"\b" + re.escape(n) + r"\b", src)]
dom_branch = bool(re.search(r"\b(dom|loop2\.DOM)\s*==", src))
dep = json.load(open("/home/claude/neumann/deploy/neumann_worker_sr14/DEPLOYMENT.json"))

out = {
    "V3a": {"verified": len(V), "base_184_kept": base <= V, "lost": sorted(base - V), "totals": dict(Counter(r["outcome"] for r in rows)),
            "wrong": sum(r["outcome"] == "WRONG" for r in rows), "same_law_as_sr12": sum(r["same_law_as_sr12"] for r in rows),
            "refuted_attempts": [(r["domain"], r["family"], r["seed"], r["refutations"], r["outcome"]) for r in refuted],
            "unknown_deferred": sum(r["status"] == "UNKNOWN(knowledge deferred)" for r in rows),
            "denied": sum(m["denied_access"] for m in sess), "child_maxrss_mb": max((m.get("child_maxrss_mb") or 0) for m in sess)},
    "V3b": v3b,
    "V4": {"family_names_in_l3s14": hits, "domain_branch_in_critique": dom_branch, "deployment_name_or_path_hits": dep["name_or_path_hits"],
           "deployment_sha256": dep["deployment_sha256"]},
    "V5": {"adopted": len(units), "with_unit": sum(units), "certified_scope_overclaims": over},
    "V6": {"learn_cpu_DX": round(sum(r["cpu"] for r in rows), 1), "learn_cpu_SR12_D": round(sum(r["sr12_cpu"] for r in rows), 1),
           "critique_cpu": round(sum(r["critique_cpu"] for r in rows), 1), "critiques": sum(r["critiques"] for r in rows),
           "critique_queries": sum(r["critique_queries"] for r in rows), "critique_points": sum(r["points"] for r in rows),
           "critique_cpu_by_form": {f: round(sum(r["critique_cpu"] for r in rows if r["form"] == f), 1) for f in sorted({r["form"] for r in rows if r["form"]})},
           "zero_point_critiques": sum(1 for r in rows if r["critiques"] and r["points"] == 0)},
}
json.dump(rows, open(f"{OUT}/evaluation.json", "w"), indent=1, default=str)
json.dump(out, open(f"{OUT}/summary.json", "w"), indent=1, default=str, ensure_ascii=False)
print(json.dumps(out, indent=1, default=str, ensure_ascii=False))
