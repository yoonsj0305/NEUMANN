"""dev check for plan.py on chosen tasks, with the same lifelong memory as the META runs"""
import sys, json, time, resource
resource.setrlimit(resource.RLIMIT_AS, (4_000_000_000, 4_000_000_000))
sys.argv = ["x"]
sys.path.insert(0, ".")
import chain as C
import ext1
from ext1 import load_modules, Module, LIB_CTX, OUT, show
import plan as PL

P = ["results/CHAIN/chain_admit1_order3_n18_top7_contract1.json", "results/CHAIN/chain_admit1_order4_n9_top7_contract1.json",
     "results/CHAIN/chain_admit1_order5_n9_top7_contract1.json", "results/CHAIN/chain_admit1_order6_n5_top7_contract1.json"]


def build():
    voc = ext1.setup(); C.VOC = voc
    lib = load_modules(voc, ["add", "mul1", "copy", "reverse"])
    add2 = json.loads((OUT / "checks" / "add2_module.json").read_text())
    lib["binary_addition"] = Module(add2, voc); LIB_CTX["binary_addition"] = lib["binary_addition"]
    C.apply_contracts(lib, voc, lambda *a: None)
    prev = {}
    for pf in P:
        for pn, ps in json.load(open(pf))["solved"].items():
            prev.setdefault(pn, ps)
    def tup(x):
        return tuple(tup(v) for v in x) if isinstance(x, list) else x
    for pn, ps in sorted(prev.items(), key=lambda kv: kv[1]["round"]):
        ptd = C.ChainTask(pn); pm = Module(C.module_from(ptd, tup(ps["expr_json"])), voc)
        pm._task_alpha = tuple(ptd.symbols); lib[pn] = pm; LIB_CTX[pn] = pm
    return lib


if __name__ == "__main__":
    lib = build()
    for n in sys.argv[1:] if len(sys.argv) > 1 else []:
        pass
    import os
    tasks = os.environ.get("TASKS", "").split(",")
    for n in tasks:
        td = C.ChainTask(n)
        C.clear_memos(lib)
        t0 = time.process_time()
        act = C.activate(td, lib, lambda *a: None)
        t1 = time.process_time()
        e, acc, st = PL.plan(td, act, C.envp, print, budget=float(os.environ.get("BUDGET", "120")), max_size=int(os.environ.get("MAXS", "7")))
        print(n, "act", len(act), f"{t1-t0:.1f}s", "->", show(e) if e else None, acc, st, flush=True)
        if e is not None:
            print("  judge", C.judge(td, e, lib), flush=True)
