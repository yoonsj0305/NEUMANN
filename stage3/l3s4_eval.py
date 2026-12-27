"""SR4 evaluator (evaluator only): kernel-domain exhaustive n = 1..4 (66,066 relations), independent audit (inputs never
observed), falsification search (2,000 density-swept relations, n = 5..12, seed 0). Predictor = the least / greatest
model of the discovered axioms, or the concept definition through another family's axiom system."""
import ast, json, time
import loop2, loop3, loop3_suite as S, loop3_ri3 as R3, vkernel as VK, vkernel_scale as VS
import l3s4_axiom as A
loop3.set_dom("rel")
res = {tuple(k.split("|")): v for k, v in json.load(open("results/L3/sr4/axioms.json")).items()}
D, desc = VK.domain("rel", (1, 4))
STRESS = list(VS.gen_density(0, 2000))
rows = []
for (fam, seed), r in sorted(res.items()):
    for phase in ("A1", "A2"):
        p = r[phase]
        if p["kind"] is not None:
            pred = A.model_fn(p); how = f"{p['kind']} {p['axioms']}"
        elif p.get("concept_definition"):
            cd = p["concept_definition"]; zf = A.model_fn(res[(cd["concept"], seed)][phase]); t = ast.literal_eval(cd["definition"])
            pred = (lambda zf, t: lambda x: (lambda z: None if z is None else A.ev(t, x, z))(zf(x)))(zf, t)
            how = f"concept {cd['concept']}: {cd['definition']}"
        else:
            rows.append({"family": fam, "seed": seed, "phase": phase, "outcome": "UNSOLVED"}); continue
        ref = S.FAMILIES["rel"][fam]
        t0 = time.process_time()
        k = VK.certify_core(D, desc, pred, ref)
        task = S.make_task(loop2.DOM, ref, f"{seed}:{fam}")
        obs = {x for q in ("train", "test", "valid") for x, _ in task[q]}
        aud = [u for u in R3.audit_inputs("rel", seed) if u not in obs]
        aw = sum(pred(u) != ref(u) for u in aud)
        st = VK.certify_core(STRESS, "stress", pred, ref)
        ok = k["status"] == "VERIFIED_ON_DOMAIN" and aw == 0 and st["status"] == "VERIFIED_ON_DOMAIN"
        rows.append({"family": fam, "seed": seed, "phase": phase, "how": how, "outcome": "VERIFIED" if ok else "WRONG",
                     "kernel": {"status": k["status"], "counts": k["counts"], "first": k["first"]},
                     "audit": {"n": len(aud), "wrong": aw}, "stress": {"status": st["status"], "counts": st["counts"]},
                     "verify_cpu": round(time.process_time() - t0, 2),
                     "cpu": p["cpu"] + p.get("concept_cpu", 0), "queries": p["queries"], "n_obs": p["n_obs"]})
    print(fam, seed, [(x["phase"], x["outcome"]) for x in rows if x["family"] == fam and x["seed"] == seed], flush=True)
json.dump(rows, open("results/L3/sr4/evaluation.json", "w"), indent=1)
