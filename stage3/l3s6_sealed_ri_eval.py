"""Same-criterion comparison (design-chat caution 2, 2026-12-11): the existing LOOP-3 engine (RI v3 base, dev runs in
results/LOOP3/ri3_dev) judged by the SR5 evaluator criterion (kernel domain + audit + 2,000-input falsification),
not by its own audit (nat audit starts at 21). Evaluator only; programs are taken as recorded."""
import ast, json, os, sys
import loop2, loop3, loop3_suite as S, loop3_ri3 as R3, vkernel as VK, splits
import l3s1_eval as E1

SPEC = {"nat": (0, 100000), "list": (0, 7), "rel": (1, 4)}
man = json.load(open("results/L3/FAMILY_MANIFEST.json"))
dev = [tuple(p) for p in man["eval_sealed"]]
splits.guard(dev, "fe840cacd7330d53", allow_eval=True)


def uses_lib(t):
    return isinstance(t, tuple) and (t[0] == "I" or (isinstance(t[0], str) and t[0].startswith("fix[")) or
                                     any(uses_lib(c) for c in t[1:]))


rows = []
for dom in ("nat", "list", "rel"):
    loop3.set_dom(dom)
    D, desc = VK.domain(dom, SPEC[dom])
    stress = E1.stress_inputs(dom)
    for s in (1, 2, 3, 4):
        seed = f"dev{s}"
        fpath = f"results/L3/sr6_sealed/RI_{dom}_s{s}.json"
        if not os.path.exists(fpath):       # killed at RI's own 5400 s wall limit (TIMEOUTS.log): no programs recorded
            import re
            log = open(f"results/L3/sr6_sealed/RI_{dom}_s{s}.log").read()
            claimed = sorted({f for m in re.findall(r"\+\d+ (\[[^\]]*\])", log) for f in ast.literal_eval(m)})
            for fam in [f for d_, f in dev if d_ == dom]:
                rows.append({"domain": dom, "family": fam, "seed": seed, "ri_audit_exact": False,
                             "outcome": "UNKNOWN", "note": "timeout 5400 s (RI dev protocol)",
                             "claimed_solved_in_log": fam in claimed})
                print(dom, fam.ljust(26), seed, "UNKNOWN timeout", fam in claimed, flush=True)
            continue
        d = json.load(open(fpath))
        for fam in d["families"]:
            ref = S.FAMILIES[dom][fam]
            v = d["solved"].get(fam)
            row = {"domain": dom, "family": fam, "seed": seed, "ri_audit_exact": bool(v and v.get("audit_exact"))}
            if v is None:
                row["outcome"] = "UNSOLVED"
            else:
                t = ast.literal_eval(v["prog"]) if v["prog"] != "x" else "x"
                if True:
                    K = VK.Kernel(dom, learned=d["ops"])     # fix[...] and I calls evaluated by the independent kernel
                    def pred(x, t=t, K=K):
                        try:
                            return K.run(t, x)
                        except Exception:
                            return None
                    k = VK.certify_core(D, desc, pred, ref)
                    task = S.make_task(loop2.DOM, ref, f"{seed}:{fam}")
                    obs = {x for p in ("train", "test", "valid") for x, _ in task[p]}
                    aud = [u for u in R3.audit_inputs(dom, seed) if u not in obs]
                    aw = sum(pred(u) != ref(u) for u in aud)
                    st = VK.certify_core(stress, "stress", pred, ref)
                    ok = k["status"] == "VERIFIED_ON_DOMAIN" and aw == 0 and st["status"] == "VERIFIED_ON_DOMAIN"
                    row.update(outcome="VERIFIED" if ok else "WRONG", prog=v["prog"], kernel=k["status"],
                               kernel_counts=k["counts"], kernel_first=k["first"], audit_wrong=aw, stress=st["status"])
            rows.append(row)
            print(dom, fam.ljust(26), seed, row["outcome"], row["ri_audit_exact"], row.get("kernel_first", ""), flush=True)
json.dump(rows, open("results/L3/sr6_sealed/ri_same_criterion.json", "w"), indent=1, default=str)
from collections import Counter
print(Counter(r["outcome"] for r in rows), "ri audit_exact", sum(r["ri_audit_exact"] for r in rows))
