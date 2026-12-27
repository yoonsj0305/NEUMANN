"""PF1 preflight (contract results/L3/L3_PF1_CONTRACT.md): three generations through the frozen SR12 deployment,
library carried across generations, wrong-prior injection, all cost components recorded. Not an evaluation.
Usage: python3 l3pf1_preflight.py DOM"""
import hashlib, json, os, sys, time
import loop2, loop3, loop3_suite as S, loop3_ri3 as R3, vkernel as VK, splits
import l3s1_eval as E1, l3s5_axiom as X, l3s7_axiom as S7
import l3w_host as H

DEPLOY = os.environ.get("PF_DEPLOY", "/home/claude/neumann/deploy/neumann_worker_sr12")
HASH = os.environ.get("PF_HASH", "0b829406865827e89047a6d958ed501c7f2916b686dcc8cddc6f1040ca6972aa")
OUT = "results/L3/pf1"
SPEC = {"nat": (0, 100000), "list": (0, 7), "rel": (1, 4)}
os.makedirs(OUT, exist_ok=True)
splits.guard(S7.PAIRS, S7.HASH, allow_eval=True)
H.WORKER_DIR = DEPLOY
H.PRICE = float(os.environ.get("PF_PRICE", "0"))          # SR17


def deploy_hash():
    files = {fn: hashlib.sha256(open(os.path.join(DEPLOY, fn), "rb").read()).hexdigest()
             for fn in sorted(os.listdir(DEPLOY)) if fn.endswith(".py")}
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()


def verify(dom, fam, seed, spec):
    """returns (outcome, execute_cpu on the kernel domain, verify_cpu)"""
    if spec is None:
        return "UNSOLVED", 0.0, 0.0
    loop3.set_dom(dom)
    D, desc = VK.domain(dom, SPEC[dom]); stress = E1.stress_inputs(dom)
    ref = S.FAMILIES[dom][fam]; pred = S7.predictor(spec)
    t0 = time.process_time()
    for x in D:
        pred(x)
    ex = time.process_time() - t0
    t0 = time.process_time()
    k = VK.certify_core(D, desc, pred, ref)
    task = S.make_task(loop2.DOM, ref, f"{seed}:{fam}")
    obs = {x for p in ("train", "test", "valid") for x, _ in task[p]}
    aw = sum(pred(u) != ref(u) for u in R3.audit_inputs(dom, seed) if u not in obs)
    st = VK.certify_core(stress, "stress", pred, ref)
    ok = k["status"] == "VERIFIED_ON_DOMAIN" and aw == 0 and st["status"] == "VERIFIED_ON_DOMAIN"
    return ("VERIFIED" if ok else "WRONG"), round(ex, 3), round(time.process_time() - t0, 3)


def wrap(t, op):
    return repr((op, X._lit(t))) if isinstance(t, str) else (op, t)


def wrong_priors(dom, seed, lib, fam_of):
    """mutate t of L2 / C1 / L3 laws with the domain's first unary op; keep those that are wrong on their source"""
    loop3.set_dom(dom)
    op = next(iter(loop2.UNARY))
    out = []
    for e in lib:
        spec = e["spec"]
        if spec["form"] not in ("L2", "C1", "L3"):
            continue
        bad = dict(spec); bad["t"] = wrap(spec["t"], op)
        fam = fam_of.get(e["id"])
        if fam is None:
            continue
        task = S.make_task(loop2.DOM, S.FAMILIES[dom][fam], f"{seed}:{fam}")
        xs = [x for p in ("train", "test", "valid") for x, _ in task[p]]
        pg, pb = S7.predictor(spec), S7.predictor(bad)
        if any(pg(x) != pb(x) for x in xs):
            out.append({"id": "wrong:" + e["id"], "spec": bad})
    return out


def wrong_priors_generic(dom, seed, lib, fam_of):
    """SR15: one generic mutation per library law (l3s15_pool.mutants: operator substitution, recursion / composition
    range, recursion base, premise swap / deletion), chosen in a fixed pseudo-random order; kept if it is wrong on its
    source task's data. The worker is not told which entries are mutated."""
    import random, l3s15_pool as P
    loop3.set_dom(dom)
    others = [("lib:" + e["id"], e["spec"]) for e in lib]
    out = []
    for e in lib:
        spec, fam = e["spec"], fam_of.get(e["id"])
        if fam is None:
            continue
        ms = list(P.mutants(spec, others))
        random.Random(f"{seed}:{e['id']}").shuffle(ms)
        task = S.make_task(loop2.DOM, S.FAMILIES[dom][fam], f"{seed}:{fam}")
        xs = [x for p in ("train", "test", "valid") for x, _ in task[p]]
        pg = S7.predictor(spec)
        for kind, bad in ms:
            try:
                pb = S7.predictor(bad)
                if any(pg(x) != pb(x) for x in xs):
                    out.append({"id": "wrong:" + e["id"], "spec": bad, "kind": kind}); break
            except Exception:
                continue
    return out


ARMS = ("U0", "U1", "D", "U1+W", "D+W")


def main(dom, seeds=None, arms=None, tag_out=""):
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (3 * 2 ** 30, 3 * 2 ** 30))     # SR15: mutated priors can explode
    fams = [f for d, f in S7.PAIRS if d == dom]
    k = len(fams)
    gens = [fams[:k // 3], fams[k // 3: 2 * k // 3], fams[2 * k // 3:]]
    report = {"domain": dom, "generations": gens, "runs": []}
    for seed in (seeds or X.SEEDS):
        for arm in (arms or ARMS):
            mode = arm.split("+")[0] + "".join(p for p in arm.split("+")[1:] if p not in ("W", "G"))   # SR16: suffixes pass through
            lib, fam_of = [], {}
            for g, gf in enumerate(gens, 1):
                h0 = deploy_hash()
                inject = []
                if "+W" in arm and g > 1:
                    inject = wrong_priors(dom, seed, [e for e in lib if not e["id"].startswith("wrong:")], fam_of)
                if "+G" in arm and g > 1:
                    inject = wrong_priors_generic(dom, seed, [e for e in lib if not e["id"].startswith("wrong:")], fam_of)
                lib_in = (lib + inject) if mode != "U0" else []
                result, back, n_obs, rc = H.run_session(mode, dom, seed, gf, lib_in)
                h1 = deploy_hash()
                rows = []
                for tid, r in result["records"].items():
                    fam = back[tid]
                    spec = H.rename(r["spec"], back)
                    o, ex, vc = verify(dom, fam, seed, spec)
                    cf = str((spec or {}).get("concept_family", ""))
                    rows.append({"family": fam, "outcome": o, "status": r.get("status"), "form": spec and spec["form"],
                                 "learn_cpu": r["cpu"], "select_cpu": (r.get("cegis") or {}).get("select_cpu", 0),
                                 "execute_cpu": ex, "verify_cpu": vc, "uses_library": cf.startswith("lib:"),
                                 "uses_wrong": cf.startswith("lib:wrong:"), "spec": spec,
                                 "critique": [{k: c.get(k) for k in ("refuted", "queries", "cpu", "state")} for c in (r.get("critique") or [])]})
                for e in result["library"]:
                    fam_of[e["id"]] = back.get(e["id"])
                if mode != "U0":
                    lib = lib + result["library"]
                run = {"seed": seed, "arm": arm, "gen": g, "hash_before": h0, "hash_after": h1, "rc": rc,
                       "denied": result["denied_access"], "child_maxrss_mb": result.get("child_maxrss_mb"),
                       "library_in": len(lib_in), "wrong_in": len(inject),
                       "library_bytes": len(json.dumps(lib_in)), "rows": rows}
                report["runs"].append(run)
                print(seed, arm, g, {"verified": sum(r["outcome"] == "VERIFIED" for r in rows), "wrong": sum(r["outcome"] == "WRONG" for r in rows),
                                     "lib": len(lib_in), "wrong_in": len(inject), "learn": round(sum(r["learn_cpu"] for r in rows), 1),
                                     "uses_lib": sum(r["uses_library"] for r in rows), "uses_wrong": sum(r["uses_wrong"] for r in rows)}, flush=True)
    tag = tag_out + ("" if not seeds else "_" + "_".join(seeds))
    json.dump(report, open(f"{OUT}/pf1_{dom}{tag}.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    a = [x for x in sys.argv[2:] if not x.startswith("dev") and not x.startswith("--")]
    sd = [x for x in sys.argv[2:] if x.startswith("dev")]
    out = next((x[6:] for x in sys.argv[2:] if x.startswith("--out=")), "")
    main(sys.argv[1], sd or None, a or None, out)
