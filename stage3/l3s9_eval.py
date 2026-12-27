"""SR9 evaluator: identity of the unified worker with SR8 E (W1), boundary (W2), Codex request (W3), cost (W4),
goal-directed C2 (G1, G2), and the library path (report only). Same verification criterion as SR5-SR8."""
import json, os, time
from collections import Counter
import loop2, loop3, loop3_suite as S, loop3_ri3 as R3, vkernel as VK, splits
import l3s1_eval as E1, l3s7_axiom as S7

SPEC = {"nat": (0, 100000), "list": (0, 7), "rel": (1, 4)}
splits.guard(S7.PAIRS, S7.HASH, allow_eval=True)
R = "results/L3/sr9/runs"
CACHE = {}


def judge(dom, fam, seed, spec):
    key = (dom, fam, seed, json.dumps(spec, sort_keys=True))
    if key in CACHE:
        return CACHE[key]
    loop3.set_dom(dom)
    if dom not in CACHE:
        CACHE[dom] = (VK.domain(dom, SPEC[dom]), E1.stress_inputs(dom))
    (D, desc), stress = CACHE[dom]
    ref = S.FAMILIES[dom][fam]
    pred = S7.predictor(spec)
    t0 = time.process_time()
    k = VK.certify_core(D, desc, pred, ref)
    task = S.make_task(loop2.DOM, ref, f"{seed}:{fam}")
    obs = {x for p in ("train", "test", "valid") for x, _ in task[p]}
    aw = sum(pred(u) != ref(u) for u in R3.audit_inputs(dom, seed) if u not in obs)
    st = VK.certify_core(stress, "stress", pred, ref)
    ok = k["status"] == "VERIFIED_ON_DOMAIN" and aw == 0 and st["status"] == "VERIFIED_ON_DOMAIN"
    CACHE[key] = ("VERIFIED" if ok else "WRONG", round(time.process_time() - t0, 1))
    return CACHE[key]


def same(a, b):
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


sr8_rows = {(r["domain"], r["family"], r["seed"]): r for r in json.load(open("results/L3/sr8/evaluation.json")) if r["arm"] == "E"}
out = {}
# ---- W1, W4: worker vs SR8 E
diff, n, cpuW, cpuE, denied = [], 0, 0.0, 0.0, 0
for dom in ("nat", "list", "rel"):
    w = json.load(open(f"{R}/W_{dom}.json"))
    e = json.load(open(f"results/L3/sr8/runs/E_{dom}.json"))["results"]
    denied += sum(m["denied_access"] for m in w["session"].values())
    for k, r in w["results"].items():
        n += 1; cpuW += r["cpu"]; cpuE += e[k]["cpu"]
        if not same(r["spec"], e[k]["spec"]):
            diff.append(k)
out["W1_identical"] = [n - len(diff), n, diff]
out["W4_learn_cpu"] = {"W": round(cpuW), "SR8_E": round(cpuE), "ratio": round(cpuW / cpuE, 3)}
# ---- W2: boundary
out["W2"] = {"denied_in_normal_runs": denied, "boundary_test": json.load(open("results/L3/sr9/boundary_test.json"))}
# ---- W3: Codex request
c = json.load(open("results/L3/sr9/codex_request_result.json"))
out["W3"] = {}
for mode, r in c.items():
    if mode == "codex_candidate":
        continue
    st = judge("rel", "redundant_edges_removed", "dev1", r["candidate"])[0] if r["candidate"] else "UNSOLVED"
    out["W3"][mode] = {"outcome": st, "same_as_codex_candidate": same(r["candidate"], c["codex_candidate"]),
                       "cpu": r.get("cpu")}
# ---- G1, G2: WG (rel differs only at the C2 stage; nat/list run the identical code path as W)
wg = json.load(open(f"{R}/WG_rel.json"))["results"]
wrel = json.load(open(f"{R}/W_rel.json"))["results"]
g_rows = []
for k, r in wg.items():
    fam, seed = k.split("|")
    if r["spec"] is None:
        o = "UNSOLVED"
    elif same(r["spec"], wrel[k]["spec"]):
        o = sr8_rows[("rel", fam, seed)]["outcome"]
    else:
        o = judge("rel", fam, seed, r["spec"])[0]
    g_rows.append({"key": k, "stage": r["stage"], "outcome": o, "cpu": r["cpu"], "cpu_W": wrel[k]["cpu"],
                   "spec_changed": not same(r["spec"], wrel[k]["spec"])})
e_ver = {k for k, r in sr8_rows.items() if r["outcome"] == "VERIFIED"}
wg_ver = {k for k, r in sr8_rows.items() if r["domain"] != "rel" and r["outcome"] == "VERIFIED"} | \
    {("rel",) + tuple(g["key"].split("|")) for g in g_rows if g["outcome"] == "VERIFIED"}
c2 = [g for g in g_rows if g["stage"] == "C2"]
out["G"] = {"verified": len(wg_ver), "SR8_E_verified": len(e_ver), "lost": sorted(map(list, e_ver - wg_ver)),
            "wrong": [g["key"] for g in g_rows if g["outcome"] == "WRONG"],
            "c2_attempts": [(g["key"], g["cpu"], g["cpu_W"], g["outcome"]) for g in c2],
            "max_c2_cpu": max((g["cpu"] for g in c2), default=None),
            "rel_learn_cpu": {"WG": round(sum(g["cpu"] for g in g_rows)), "W": round(sum(g["cpu_W"] for g in g_rows))}}
# ---- library path (report only)
lib = {}
for arm in ("LIBwith", "LIBwithout"):
    cnt, c1, cpu = Counter(), 0, 0.0
    for dom in ("nat", "list", "rel"):
        d = json.load(open(f"{R}/{arm}_{dom}.json"))
        for k, r in d["results"].items():
            fam, seed = k.split("|")
            o = judge(dom, fam, seed, r["spec"])[0] if r["spec"] else "UNSOLVED"
            cnt[o] += 1; cpu += r["cpu"]
            c1 += r["stage"] == "C1" and str(r["spec"].get("concept_family", "")).startswith("lib:")
    lib[arm] = {"outcomes": dict(cnt), "C1_from_library": c1, "learn_cpu": round(cpu)}
out["library"] = lib
out["answers"] = {
    "worker (W1-W4)": "예" if (not diff and denied == 0 and all(v == "BLOCKED" for v in out["W2"]["boundary_test"].values())
                               and out["W3"]["W"]["outcome"] == "VERIFIED" and out["W4_learn_cpu"]["ratio"] <= 1.1) else "아니오",
    "goal-directed C2 (G1-G2)": "예" if (not out["G"]["lost"] and not out["G"]["wrong"] and (out["G"]["max_c2_cpu"] or 0) <= 24) else "아니오",
}
json.dump(out, open("results/L3/sr9/summary.json", "w"), indent=1, default=str, ensure_ascii=False)
print(json.dumps(out, indent=1, default=str, ensure_ascii=False))
