"""SR15 evaluator judge (copy of the SR12/SR14 judge: kernel domain + audit inputs + stress inputs)."""
import json
import loop2, loop3, loop3_suite as S, loop3_ri3 as R3, vkernel as VK, l3s1_eval as E1, l3s7_axiom as S7

SPEC = {"nat": (0, 100000), "list": (0, 7), "rel": (1, 4)}
CACHE, DOMS = {}, {}


def judge(dom, fam, seed, spec):
    if spec is None:
        return "UNSOLVED"
    key = (dom, fam, seed, json.dumps(spec, sort_keys=True, default=str))
    if key not in CACHE:
        loop3.set_dom(dom)
        if dom not in DOMS:
            DOMS[dom] = (VK.domain(dom, SPEC[dom]), E1.stress_inputs(dom))
        (D, desc), stress = DOMS[dom]
        ref = S.FAMILIES[dom][fam]
        try:
            pred = S7.predictor(spec)
            k = VK.certify_core(D, desc, pred, ref)
            task = S.make_task(loop2.DOM, ref, f"{seed}:{fam}")
            obs = {x for p in ("train", "test", "valid") for x, _ in task[p]}
            aw = sum(pred(u) != ref(u) for u in R3.audit_inputs(dom, seed) if u not in obs)
            st = VK.certify_core(stress, "stress", pred, ref)
            CACHE[key] = "VERIFIED" if k["status"] == "VERIFIED_ON_DOMAIN" and aw == 0 and st["status"] == "VERIFIED_ON_DOMAIN" else "WRONG"
        except Exception:
            CACHE[key] = "WRONG"
    return CACHE[key]
