"""SR1 strong standard control S: human schemas (generic if-then-else and recursion forms) with the same authority
(train/test/valid labels, queries to the phenomenon) and the same wall/memory caps as the learner arms. Uses the
frozen functions of loop3_cause / loop3_cause2 unchanged, with the independent audit REMOVED from acceptance
(A = [] and an empty 'final' part), so acceptance is policy-observable only. Order: H_cond -> H_rec_closure ->
H_reccond; stop at the first accepted candidate. Output: an executable claim for the evaluator.
Usage: python3 l3s1_std.py dom fam seed out.json"""
import json, sys, time, resource
import loop2, loop3, loop3_suite as S
import loop3_cause as C, loop3_cause2 as C2

def _x(t):
    """loop3_cause terms use leaves x (current input) and r (recursive value); the kernel's rec form reads the same"""
    import ast
    return ast.literal_eval(t) if isinstance(t, str) else t


if __name__ == "__main__":
    dom, fam, seed, out = sys.argv[1:5]
    resource.setrlimit(resource.RLIMIT_AS, (2 * 2 ** 30, 2 * 2 ** 30))
    loop3.set_dom(dom)
    ref = S.FAMILIES[dom][fam]
    task = dict(S.make_task(loop2.DOM, ref, f"{seed}:{fam}"))
    task["final"] = []                      # not used for acceptance (policy-observable parts only)
    q = {"n": 0}
    t0 = time.process_time()
    rec = {"arm": "S", "domain": dom, "family": fam, "seed": seed}
    claim = None
    try:
        r = C.h_cond(task, ref, [], list(loop2.UNARY) + list(loop2.BINARY))
        ok = [c for c in r if c["exact"]]
        rec["H_cond"] = {"candidates": len(r), "accepted": bool(ok)}
        if ok:
            c = ok[0]
            claim = {"kind": "m0", "comb": repr(("DUP", "DUP", ("P", 0), "SWAP", ("P", 1), "EQ", ("IF", (("P", 2),), (("P", 3),)))),
                     "fills_P": [c["p"], c["q"], c["a"], c["b"]], "fills_Q": [], "schema": "H_cond"}
        if claim is None:
            for name, fn in (("H_rec_closure", C2.h_rec_closure), ("H_reccond", C2.h_reccond)):
                r = fn(task, ref, [], q)
                ok = [c for c in r if c["exact"]]
                rec[name] = {"candidates": len(r), "accepted": bool(ok)}
                if ok:
                    c = ok[0]
                    h = loop2.UNARY[c["h"]]
                    u = task["train"][0][0]
                    for _ in range(400):                 # base value: one query at the fixed point of h
                        w = h(u)
                        if w == u:
                            break
                        u = w
                    q["n"] += 1
                    base = ref(u)
                    if name == "H_rec_closure":
                        claim = {"kind": "rec", "prog": repr(("rec", c["h"], base, _x(c["F"]))), "schema": name}
                    else:
                        claim = {"kind": "rec", "prog": repr(("reccond", c["h"], base, _x(c["a"]), _x(c["b"]), _x(c["p"]), _x(c["q"]))),
                                 "schema": name}
                    break
    except MemoryError:
        rec["status"] = "UNKNOWN (memory 2 GiB)"
    rec.update({"found": claim is not None, "accepted": claim is not None, "claim": claim, "queries": q["n"],
                "cpu_total": round(time.process_time() - t0, 2)})
    json.dump(rec, open(out, "w"), indent=1, default=str)
    print("RESULT", {k: rec.get(k) for k in ("found", "claim", "cpu_total")}, flush=True)

