"""LOOP-2 diagnostics on the (now dev) LOOP-2 worlds. Not a verdict. Frozen loop2.py is imported, not edited.
S: B with backward depth 0 -- one forward pool shared by all unsolved tasks, meeting only the outputs themselves.
Separates pool sharing from backward semantics in B's gain (design chat 2026-12-08)."""
import json, sys
import loop2
if __name__ == "__main__":
    cond, dom, wtype, seed, out = sys.argv[1:6]
    loop2.set_domain(dom)
    if cond == "S":
        loop2.BACK_DEPTH = 0
        res = loop2.run_condition("B", seed, wtype, log=lambda s: print(s, flush=True))
        res["cond"] = "S"
    else:
        raise SystemExit("unknown diagnostic")
    json.dump(res, open(out, "w"), default=str)
