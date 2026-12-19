"""Sealed-family runner (contract results/L3/L3_SR6_SEALED_CONTRACT.md). Runs the FROZEN engines on the 23 sealed
families; only the family list changes (checked by splits.guard against the contract's hash, allow_eval=True).
  B  : SR5 engine (l3s5_axiom.run) with its family-list function replaced by the sealed list for `dom`
  E1/E2/E4 : SR6 engine (l3s6_axiom.run_pairs)
  RI : LOOP-3 RI v3 (loop3_ri3.run, condition ISD) with loop3_suite.families replaced by the sealed list
Usage: python3 l3s6_sealed.py ARM dom out.json [seed]"""
import json, resource, sys, time
import splits, loop3_suite as S

MAN = json.load(open("results/L3/FAMILY_MANIFEST.json"))
EV = [tuple(p) for p in MAN["eval_sealed"]]
H = "fe840cacd7330d53"
assert MAN["eval_hash"] == H
arm, dom, out = sys.argv[1:4]
splits.guard(EV, H, allow_eval=True)
fams = [f for d, f in EV if d == dom]
if arm == "B":
    import l3s5_axiom as X
    X.dev_families = lambda d: list(fams)
    X.run(dom, out)
elif arm in ("E1", "E2", "E4"):
    import l3s6_axiom as Z
    Z.run_pairs(arm, dom, out, EV, H, allow_eval=True)
elif arm == "RI":
    import loop3_ri3 as R3
    seed = sys.argv[4]
    orig = S.families
    S.families = lambda d, which, commit: [f for f in orig(d, "eval", commit) if (d, f) in set(EV)]
    resource.setrlimit(resource.RLIMIT_AS, (2 * 2 ** 30, 2 * 2 ** 30))
    t0 = time.process_time()
    try:
        res = R3.run("ISD", dom, seed, splits.COMMIT, log=lambda s: print(s, flush=True))
    except MemoryError:
        res = {"cond": "ISD", "domain": dom, "seed": seed, "status": "OOM", "cpu": round(time.process_time() - t0, 2)}
    json.dump(res, open(out, "w"), default=str)
else:
    raise SystemExit("unknown arm")
