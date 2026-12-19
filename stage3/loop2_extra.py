"""LOOP-2 report-only quantities (not part of the verdict)."""
import json, os, ast
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "LOOP2")
def nI(p):
    if p == "x": return 0
    if p[0] in ("I", "H"): return 1 + nI(p[2])
    return sum(nI(c) for c in p[1:])
out = {}
for dom in ("list", "int"):
    tot = learned_back = 0
    for k in range(1, 6):
        d = json.load(open(f"{D}/B_{dom}_latent_w{k}.json"))
        for v in d["solved"].values():
            if v["via"] == "bidir":
                tot += 1
                full, fwd = ast.literal_eval(v["prog"]), ast.literal_eval(v["forward_part"])
                learned_back += nI(full) > nI(fwd)
    cpu = {c: round(sum(json.load(open(f"{D}/{c}_{dom}_latent_w{k}.json"))["cpu"] for k in range(1, 6)))
           for c in ("F", "L", "L8", "M", "A", "B", "J", "O")}
    mem = {c: max(json.load(open(f"{D}/{c}_{dom}_latent_w{k}.json"))["maxrss_mb"] for k in range(1, 6))
           for c in ("F", "L", "L8", "M", "A", "B", "J", "O")}
    out[dom] = {"B_bidir_solutions": tot, "with_learned_op_in_backward_chain": learned_back, "cpu_sum": cpu, "maxrss_mb": mem}
json.dump(out, open(f"{D}/loop2_extra.json", "w"), indent=1)
print(json.dumps(out, indent=1))
