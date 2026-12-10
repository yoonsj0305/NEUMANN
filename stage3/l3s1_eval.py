"""SR1 evaluator (evaluator only; nothing here feeds the learner). For every attempt JSON: kernel certificate on the
contract domain, independent audit (audit inputs never observed by the task), falsification search (2,000 generated
inputs), outcome class VERIFIED / WRONG / UNSOLVED / UNKNOWN, verification CPU, and M1 labels for acquired
combinators (SAMPLED vs FINITE_EXHAUSTIVE(U=3)).
Usage: python3 l3s1_eval.py DIR [DIR ...] -> DIR/evaluation.json"""
import ast, glob, itertools, json, math, random, sys, time
import loop2, loop3, loop3_suite as S, loop3_ri3 as R3, vkernel as VK, vkernel_scale as VS
import l3_m0 as M, l3_ref as REF

SPEC = {"nat": (0, 100000), "list": (0, 7), "rel": (1, 4)}


def stress_inputs(dom, n=2000, seed=0):
    r = random.Random(seed)
    if dom == "nat":
        return [int(10 ** (r.random() * 6)) for _ in range(n)]
    if dom == "list":
        out = []
        for k in range(n):
            p = [0, .3, .6, .9][k % 4]
            L = r.randrange(0, 41)
            a = []
            for i in range(L):
                a.append(a[-1] if a and r.random() < p else r.randrange(4))
            out.append(tuple(a))
        return out
    return list(VS.gen_density(seed, n))


def candidate_fn(dom, d):
    K = VK.Kernel(dom)
    if d.get("arm") == "S":
        c = d["claim"]
        if c["kind"] == "rec":
            p = ast.literal_eval(c["prog"])
            return lambda x: K.run(p, x), ("rec", c["prog"])
        d = dict(d, comb=c["comb"], fills_P=c["fills_P"], fills_Q=c["fills_Q"])
    comb = ast.literal_eval(d["comb"])
    fp = [ast.literal_eval(p) for p in d["fills_P"]]; fq = [ast.literal_eval(p) for p in d["fills_Q"]]
    return lambda x: VK.run_m0(K, comb, fp, fq, x), ("m0", comb, fp, fq)


def cert(dom, fam, d, kind):
    ref = S.FAMILIES[dom][fam]
    if kind[0] == "rec":
        return VK.certify(dom, kind[1], [], ref, SPEC[dom])
    return VK.certify_m0(dom, kind[1], kind[2], kind[3], ref, SPEC[dom])


def sig_exhaustive(comb, nP, nQ, U=3):
    """behaviour of a combinator over ALL hole functions on a U-element universe (finite-universe exhaustive)"""
    funs1 = list(itertools.product(range(U), repeat=U))
    funs2 = list(itertools.product(range(U), repeat=U * U))
    out = []
    for fp in itertools.product(funs1, repeat=nP):
        for fq in itertools.product(funs2[:: max(1, len(funs2) // 81)], repeat=nQ):   # Q: 81-function subsample
            P = [(lambda t: lambda v: t[v])(t) for t in fp]
            Q = [(lambda t: lambda u, w: t[u * U + w])(t) for t in fq]
            out.append(tuple(M.run(comb, x, P, Q) for x in range(U)))
    return tuple(out), nQ == 0


def m1(comb):
    res = {}
    import l3_eval as E1
    sample = E1.m1(comb)
    for name, ref in REF.REFS.items():
        nP = sum(1 for h in M.holes(comb) if h[0] == "P"); nQ = sum(1 for h in M.holes(comb) if h[0] == "Q")
        rP = sum(1 for h in M.holes(ref) if h[0] == "P"); rQ = sum(1 for h in M.holes(ref) if h[0] == "Q")
        fin = None
        if (nP, nQ) == (rP, rQ) and nP + nQ <= 3:
            a, full = sig_exhaustive(comb, nP, nQ); b, _ = sig_exhaustive(ref, rP, rQ)
            fin = {"equal": a == b, "label": "FINITE_EXHAUSTIVE(U=3)" if full else "FINITE_EXHAUSTIVE(U=3, Q subsampled)"}
        res[name] = {"sampled": sample[name], "finite": fin}
    return res


def evaluate_file(f):
    d = json.load(open(f))
    sup = f.replace(".json", ".sup.json")
    try:
        sp = json.load(open(sup))
    except Exception:
        sp = {}
    row = {"file": f.split("/")[-1], "arm": d.get("arm"), "domain": d.get("domain"), "family": d.get("family"),
           "seed": d.get("seed"), "cpu_lifecycle": sp.get("cpu", d.get("cpu_total")), "maxrss_mb": sp.get("maxrss_mb"),
           "queries": d.get("queries"), "candidates": (d.get("stage1_expanded") or 0) + (d.get("stage2_expanded") or 0),
           "if_evals": d.get("stage1_if_evals"), "sketch_calls": d.get("stage1_sketch_calls"),
           "qrel_rejected": d.get("qrel_rejected")}
    if "UNKNOWN" in str(d.get("status", "")) or sp.get("returncode") == 124:
        row["outcome"] = "UNKNOWN"
        return row
    if not d.get("accepted"):
        row["outcome"] = "UNSOLVED"
        return row
    dom, fam = d["domain"], d["family"]
    loop3.set_dom(dom)
    t0 = time.process_time()
    cand, kind = candidate_fn(dom, d)
    c = cert(dom, fam, d, kind)
    task = S.make_task(loop2.DOM, S.FAMILIES[dom][fam], f"{d['seed']}:{fam}")
    obs = {x for p in ("train", "test", "valid") for x, _ in task[p]}
    ref = S.FAMILIES[dom][fam]
    A = [u for u in R3.audit_inputs(dom, d["seed"]) if u not in obs]
    audit_wrong = sum(1 for u in A if cand(u) != ref(u))
    st = VK.certify_core(stress_inputs(dom), "stress", cand, ref)
    row.update({"kernel": {k: c[k] for k in ("status", "counts", "first", "domain_size")},
                "audit": {"n": len(A), "wrong": audit_wrong},
                "stress": {"status": st["status"], "counts": st["counts"], "first": st["first"]},
                "verify_cpu": round(time.process_time() - t0, 2)})
    good = c["status"] == "VERIFIED_ON_DOMAIN" and audit_wrong == 0 and st["status"] == "VERIFIED_ON_DOMAIN"
    row["outcome"] = "VERIFIED" if good else "WRONG"
    if d.get("comb") and d.get("arm") != "S":
        row["comb"] = d["comb"]; row["fills_P"] = d.get("fills_P"); row["fills_Q"] = d.get("fills_Q")
        row["m1"] = m1(ast.literal_eval(d["comb"]))
    if d.get("arm") == "S":
        row["claim"] = d["claim"]
    return row


if __name__ == "__main__":
    for D in sys.argv[1:]:
        rows = []
        for f in sorted(glob.glob(D + "/*.json")):
            if f.endswith((".sup.json", ".lib.json", "evaluation.json")):
                continue
            rows.append(evaluate_file(f))
            r = rows[-1]
            print(r["file"].ljust(44), r["outcome"].ljust(9), r.get("cpu_lifecycle"), r.get("kernel", {}).get("status", ""),
                  r.get("audit", ""), r.get("stress", {}).get("status", ""), flush=True)
        json.dump(rows, open(D + "/evaluation.json", "w"), indent=1, default=str)
