"""EVALUATOR (L3-SR0): G0 audits, M1 identification against l3_ref, kernel certificates for accepted dev solutions.
Imports l3_ref (allowed here, never in the learner)."""
import ast, glob, json, re, sys
import l3_m0 as M, l3_ref as R

LEARNER = ["l3_m0.py", "l3_search.py", "l3_learn.py", "l3_dev.py", "l3_dev_seq.py"]


def g0():
    out = {}
    # G0-a: no single M0 instruction (with any hole) is signature-equal to a reference combinator
    singles = [(t,) for t in M.ATOMS] + [(("P", 0),), (("Q", 0),), (("LOOP", (("P", 0),)),)]
    eq = []
    for s in singles:
        for name, ref in R.REFS.items():
            if sig(s) == sig(ref):
                eq.append((repr(s), name))
    out["G0a_single_instruction_equal_to_reference"] = eq
    # G0-b: the learner never imports l3_ref
    out["G0b_learner_imports_ref"] = [f for f in LEARNER if re.search(r"^\s*(import|from)\s+l3_ref", open(f).read(), re.M)]
    # G0-c: no domain or family names in decision code (search / machine)
    names = ["collatz", "popcount", "collapse", "digital", "nat", "rel", "list", "closure", "descendant"]
    out["G0c_names_in_decision_code"] = [(f, n) for f in ("l3_m0.py", "l3_search.py") for n in names
                                         if re.search(r"['\"]" + n, open(f).read())]
    return out


def sig(prog):
    out = []
    for P, Q in M.BIND:
        for x in range(M.U):
            out.append(M.run(prog, x, P, Q))
    return tuple(out)


def contains(prog, ref):
    """ref occurs as a contiguous token run (at any nesting level) up to hole renumbering"""
    def runs(p):
        p = tuple(p)
        for i in range(len(p)):
            for j in range(i + 1, len(p) + 1):
                yield p[i:j]
        for t in p:
            if type(t) is tuple and t[0] == "IF":
                yield from runs(t[1]); yield from runs(t[2])
            elif type(t) is tuple and t[0] == "LOOP":
                yield from runs(t[1])
    import l3_search as LS
    r0 = LS.abstract(ref)[0]
    return any(LS.abstract(seg)[0] == r0 for seg in runs(prog))


def drop_holes(prog, gone):
    """remove the P holes in `gone` (= identity function) and renumber the rest canonically"""
    import l3_search as LS
    def go(p):
        out = []
        for t in p:
            if type(t) is tuple and t[0] == "P" and t[1] in gone:
                continue
            if type(t) is tuple and t[0] == "IF":
                out.append(("IF", go(t[1]), go(t[2])))
            elif type(t) is tuple and t[0] == "LOOP":
                out.append(("LOOP", go(t[1])))
            else:
                out.append(t)
        return tuple(out)
    return LS.abstract(go(prog))[0]


def m1(comb):
    """equivalent: same behaviour on the binding sample; equivalent_up_to_identity_holes: after setting some P holes
    of the acquired combinator to the identity (a composed hole a(b(x)) covers the reference's single hole);
    contains: the reference occurs as a token run inside the acquired combinator"""
    import itertools
    res = {}
    ph = [h[1] for h in M.holes(comb) if h[0] == "P"]
    for name, ref in R.REFS.items():
        eq = len(M.holes(comb)) == len(M.holes(ref)) and sig(comb) == sig(ref)
        eq_id = eq
        for k in range(1, len(ph)):
            for gone in itertools.combinations(ph, k):
                c2 = drop_holes(comb, set(gone))
                if len(M.holes(c2)) == len(M.holes(ref)) and sig(c2) == sig(ref):
                    eq_id = True
        res[name] = {"equivalent": eq, "equivalent_up_to_identity_holes": eq_id, "contains": contains(comb, ref)}
    return res


if __name__ == "__main__":
    print(json.dumps(g0(), indent=1))


def evaluate_dev(dirpath, out):
    """kernel certificates (evaluator only) + independent audit + M1 for every accepted dev solution"""
    import loop2, loop3, loop3_suite as S, vkernel as VK, loop3_ri3 as R3
    import l3_m0 as M0
    rows = []
    for f in sorted(glob.glob(dirpath + "/*_*_*_dev?.json")):
        if f.endswith(".sup.json") or f.endswith(".lib.json"):
            continue
        d = json.load(open(f))
        row = {"file": f.split("/")[-1], "found": d.get("found"), "accepted": d.get("accepted"),
               "status": d.get("status"), "cpu": d.get("cpu_total"), "queries": d.get("queries"),
               "stage1_evals": d.get("stage1_expanded"), "stage2_evals": d.get("stage2_expanded"),
               "used_lib": d.get("used_lib")}
        if d.get("accepted"):
            comb = ast.literal_eval(d["comb"])
            dom, fam = d["domain"], d["family"]
            spec = {"nat": (0, 100000), "list": (0, 7), "rel": (1, 3)}[dom]
            row["kernel"] = VK.certify_m0(dom, comb, d["fills_P"], d["fills_Q"], S.FAMILIES[dom][fam], spec)
            # independent audit (inputs never observed by the task), evaluator only
            loop3.set_dom(dom)
            task = S.make_task(loop2.DOM, S.FAMILIES[dom][fam], f"{d['seed']}:{fam}")
            obs = {x for p in ("train", "test", "valid") for x, _ in task[p]}
            K = VK.Kernel(dom)
            fp = [ast.literal_eval(p) for p in d["fills_P"]]; fq = [ast.literal_eval(p) for p in d["fills_Q"]]
            A = [u for u in R3.audit_inputs(dom, d["seed"]) if u not in obs]
            bad = sum(VK.run_m0(K, comb, fp, fq, u) != S.FAMILIES[dom][fam](u) for u in A)
            row["audit"] = {"n": len(A), "wrong": bad}
            row["m1"] = m1(comb)
            row["comb"] = d["comb"]; row["fills_P"] = d["fills_P"]; row["fills_Q"] = d["fills_Q"]
        rows.append(row)
    json.dump({"g0": g0(), "rows": rows}, open(out, "w"), indent=1)
    return rows
