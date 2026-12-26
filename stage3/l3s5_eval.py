"""SR5 evaluator (evaluator only): kernel-domain exhaustive (nat [0,100000], list length 0-7, rel n = 1..4), audit,
falsification search (2,000 inputs) for every law system; the same for the human-schema standard S; the existing
LOOP-3 engine's audit-exact status (RI v3 base, no kernel) as reported."""
import ast, json, os, sys, time
import loop2, loop3, loop3_suite as S, loop3_ri3 as R3, vkernel as VK
import l3s5_axiom as X, l3s1_eval as E1
SPEC = {"nat": (0, 100000), "list": (0, 7), "rel": (1, 4)}
rows = []
for dom in ("nat", "list", "rel"):
    loop3.set_dom(dom)
    res = json.load(open(f"results/L3/sr5/{dom}.json"))
    D, desc = VK.domain(dom, SPEC[dom])
    stress = E1.stress_inputs(dom)
    ri = {}
    for s in (1, 2, 3, 4):
        f = f"results/LOOP3/ri3_dev/ISD_{dom}_s{s}.json"
        if os.path.exists(f):
            d = json.load(open(f))
            for fam, st in d["status_by_family"].items():
                ri[(fam, f"dev{s}")] = bool(d["solved"].get(fam, {}).get("audit_exact"))
    for key, r in sorted(res.items()):
        fam, seed = key.split("|")
        ref = S.FAMILIES[dom][fam]
        row = {"domain": dom, "family": fam, "seed": seed, "form": r["spec"]["form"] if r["spec"] else None,
               "cpu": r["cpu"], "queries": r["queries"], "status": r.get("status"), "ri_audit_exact": ri.get((fam, seed))}
        if r["spec"] is None:
            row["outcome"] = "UNKNOWN" if r.get("status") else "UNSOLVED"
        else:
            pred = X.predictor(r["spec"])
            t0 = time.process_time()
            k = VK.certify_core(D, desc, pred, ref)
            task = S.make_task(loop2.DOM, ref, f"{seed}:{fam}")
            obs = {x for p in ("train", "test", "valid") for x, _ in task[p]}
            aud = [u for u in R3.audit_inputs(dom, seed) if u not in obs]
            aw = sum(pred(u) != ref(u) for u in aud)
            st = VK.certify_core(stress, "stress", pred, ref)
            ok = k["status"] == "VERIFIED_ON_DOMAIN" and aw == 0 and st["status"] == "VERIFIED_ON_DOMAIN"
            row.update({"outcome": "VERIFIED" if ok else "WRONG", "kernel": k["status"], "kernel_counts": k["counts"],
                        "kernel_first": k["first"], "audit_wrong": aw, "audit_n": len(aud), "stress": st["status"],
                        "verify_cpu": round(time.process_time() - t0, 1), "spec": r["spec"]})
        # standard S on the same attempt
        sb = f"results/L3/sr5/S/S_{dom}_{fam}_{seed}"
        if os.path.exists(sb + ".json"):
            ev = E1.evaluate_file(sb + ".json")
            row["S"] = ev["outcome"]
        else:
            row["S"] = "UNKNOWN"
        rows.append(row)
        print(dom, fam.ljust(26), seed, row["outcome"].ljust(9), row["form"], "| S", row["S"], "| RI", row["ri_audit_exact"], flush=True)
json.dump(rows, open("results/L3/sr5/evaluation.json", "w"), indent=1, default=str)
