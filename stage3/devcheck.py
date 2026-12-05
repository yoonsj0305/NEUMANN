"""dev check: preload the 14 programs discovered in the held-out learning run (and their experience),
then solve the 4 tasks that failed there with the new relevance rule."""
import sys, json, time
sys.argv = ['x']
sys.path.insert(0, '.')
import chain
from chain import *
voc = setup(); chain.VOC = voc
lib = load_modules(voc, ["add", "mul1", "copy", "reverse"])
add2 = json.loads((OUT / "checks" / "add2_module.json").read_text())
lib["binary_addition"] = Module(add2, voc); LIB_CTX["binary_addition"] = lib["binary_addition"]
apply_contracts(lib, voc, log=lambda *a: None)
res = json.load(open("results/CHAIN/chain_admit1_order3_n18_top7_contract1.json"))
def tup(x):
    return tuple(tup(v) for v in x) if isinstance(x, list) else x
for n, s in sorted(res["solved"].items(), key=lambda kv: kv[1]["round"]):
    td = ChainTask(n); e = tup(s["expr_json"])
    m = Module(module_from(td, e), voc); m._task_alpha = tuple(td.symbols); lib[n] = m; LIB_CTX[n] = m
    ex = chain.EXPERIENCE.setdefault(frozenset(td.symbols), {})
    for c in s["calls"]: ex[c] = ex.get(c, 0) + 1
print("experience", {"".join(sorted(k)): v for k, v in chain.EXPERIENCE.items()}, flush=True)
for n in sys.argv[1:] if len(sys.argv) > 1 else ["bin_mul3", "bin_mul4", "bin_poly", "dec_cube"]:
    pass
for n in ["bin_mul3", "bin_poly", "bin_mul4", "dec_cube"]:
    td = ChainTask(n)
    e, acc, cpu, how = solve(td, lib, lambda s: print(s, flush=True) if "prefix" in s or "active" in s else None)
    print("RESULT", n, show(e) if e else None, acc, round(cpu, 1), flush=True)
    if e: print("JUDGE", n, judge(td, e, lib), flush=True)
