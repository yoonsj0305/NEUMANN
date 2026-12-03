"""dev check for knowledge control: preload all programs discovered so far (lifelong memory) and solve the
three tasks the previous held-out run failed on."""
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
def tup(x): return tuple(tup(v) for v in x) if isinstance(x, list) else x
for f in ["results/CHAIN/chain_admit1_order3_n18_top7_contract1.json", "results/CHAIN/chain_admit1_order4_n9_top7_contract1.json"]:
    for n, s in sorted(json.load(open(f))["solved"].items(), key=lambda kv: kv[1]["round"]):
        if n in lib: continue
        td = ChainTask(n); m = Module(module_from(td, tup(s["expr_json"])), voc); m._task_alpha = tuple(td.symbols)
        lib[n] = m; LIB_CTX[n] = m
        ex = chain.EXPERIENCE.setdefault(chain.exp_key(td), {})
        for c in s["calls"]: ex[c] = ex.get(c, 0) + 1
print("library", len(lib), flush=True)
for n in ["str_rev_dup", "str_pal_rev", "dec_poly"]:
    td = ChainTask(n)
    e, acc, cpu, how = solve(td, lib, lambda s: print(s, flush=True) if ("prefix" in s or "evidence" in s) else None)
    print("RESULT", n, show(e) if e else None, acc, round(cpu, 1), flush=True)
    if e: print("JUDGE", n, judge(td, e, lib), flush=True)
