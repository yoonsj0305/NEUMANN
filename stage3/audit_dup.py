"""N10 audit: is an evaluation task the same function as one stored module (any mapping of its inputs)?"""
import sys, json, itertools, resource
sys.argv = ["x"]
import chain2 as C, ext1, indep
from ext1 import load_modules, Module, LIB_CTX, OUT
P = ["results/CHAIN/chain_admit1_order3_n18_top7_contract1.json", "results/CHAIN/chain_admit1_order4_n9_top7_contract1.json",
     "results/CHAIN/chain_admit1_order5_n9_top7_contract1.json", "results/CHAIN/chain_admit1_order6_n5_top7_contract1.json"]
voc = ext1.setup(); C.VOC = voc
lib = load_modules(voc, ["add", "mul1", "copy", "reverse"])
lib["binary_addition"] = Module(json.loads((OUT / "checks" / "add2_module.json").read_text()), voc); LIB_CTX["binary_addition"] = lib["binary_addition"]
C.apply_contracts(lib, voc, lambda *a: None)
def tup(x): return tuple(tup(v) for v in x) if isinstance(x, list) else x
prev = {}
for pf in P:
    for pn, ps in json.load(open(pf))["solved"].items(): prev.setdefault(pn, ps)
for pn, ps in sorted(prev.items(), key=lambda kv: kv[1]["round"]):
    ptd = C.ChainTask(pn, n_fit=300, n_sel=10); pm = Module(C.module_from(ptd, tup(ps["expr_json"])), voc); lib[pn] = pm; LIB_CTX[pn] = pm
import os
itasks, idesc = indep.make(os.environ.get("SEED", "43889f359499b53b3f43237251b54721f05f90ac"))
C.TASKS.update(itasks)
sets = {"META2": list(C.META2), "META3": list(C.META3), "IND": list(itasks)}
out = {}
for sname, names in sets.items():
    for n in names:
        td = C.ChainTask(n, n_fit=64, n_sel=4)
        envs = [C.envp(p, td.kind, td.k) for p, _ in td.fit_s]
        ys = [tuple(y) for _, y in td.fit_s]
        segs = [list(e["X"]) if td.k > 1 else [e["x"]] for e in envs]
        hit = None
        for mn, m in lib.items():
            for mp in itertools.product(range(len(segs[0])), repeat=m.arity):
                try:
                    o = m.call_many([tuple(s[i] for i in mp) for s in segs])
                except Exception:
                    break
                if all(a is not None and tuple(a) == y for a, y in zip(o, ys)):
                    hit = (mn, mp); break
            if hit: break
        out[n] = hit
        print(sname, n, idesc.get(n, ""), "-> SAME AS" if hit else "-> new", hit or "", flush=True)
json.dump({k: (list(map(str, v)) if v else None) for k, v in out.items()}, open(f"results/CHAIN/audit_dup_{os.environ.get('SEED', '43889f3')[:7]}{os.environ.get('SEED', '')[40:].replace(':', '_')}.json", "w"), indent=1)
