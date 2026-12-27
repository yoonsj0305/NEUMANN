"""Exact equivalence of learned concept units with the hidden ground-truth machines (2026-12-04).
Breadth-first search over pairs (learned state, true state) from the start pair: two deterministic Mealy machines
are equivalent on all inputs iff every reachable pair agrees on every input symbol (output equal, transition
defined). This is a complete proof over the finite product graph, not a sample."""
import json, sys
sys.argv, res_file, seed = ["x"], sys.argv[1], sys.argv[2]
sys.path.insert(0, ".")
import indep
indep.make_fsm(seed)
R = json.load(open(res_file))
out = {}
for name, spec in R["concept_units"].items():
    task = name.replace("concept_", "").split("#")[0]
    A, d, l, typ = indep.MACHINES[task]
    expr = R["solved"].get(task, {}).get("expr", "")
    in_rev = "reverse(x)" in expr and f"{name}(reverse(x))" in expr.replace(" ", "")
    mj = spec["machine"]
    dl = {(s, a): t for s, a, t in mj["delta"]}; ll = {(s, a): o for s, a, o in mj["lam"]}
    if (typ == "RI") != in_rev and typ != "RI":
        out[name] = "view differs from the generating machine; not checked"
        continue
    seen, st, verdict = {(0, 0)}, [(0, 0)], "EQUIVALENT (proof: all reachable state pairs agree)"
    while st and verdict.startswith("EQ"):
        sl, s_t = st.pop()
        for a in A:
            if (sl, a) not in dl:
                verdict = f"PARTIAL: learned machine undefined at state {sl} on '{a}'"
                break
            if ll[(sl, a)] != l[(s_t, a)]:
                verdict = f"NOT EQUIVALENT: output differs at pair ({sl},{s_t}) on '{a}'"
                break
            nxt = (dl[(sl, a)], d[(s_t, a)])
            if nxt not in seen:
                seen.add(nxt); st.append(nxt)
    out[name] = verdict
    print(name, typ, mj["n_states"], verdict)
json.dump(out, open(res_file.replace(".json", "_equiv.json"), "w"), indent=1)
print({v.split(" ")[0]: sum(1 for x in out.values() if x.split(" ")[0] == v.split(" ")[0]) for v in out.values()})
