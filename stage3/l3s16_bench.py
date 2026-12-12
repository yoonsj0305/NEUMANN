"""SR16 in-process session bench: python3 l3s16_bench.py MODE DOM SEED [compose] [check]. Prints CPU and a digest of
the adopted laws (to compare variants)."""
import hashlib, json, sys, time
MODE, DOM, SEED = sys.argv[1:4]
flags = set(sys.argv[4:])
import loop2, loop3, loop3_suite as S, l3s7_axiom as S7, l3w_host as H
loop3.set_dom(DOM)
refs, tasks = {}, []
for fam in [f for d, f in S7.PAIRS if d == DOM]:
    tid = H.opaque(DOM, fam, SEED); ref = S.FAMILIES[DOM][fam]; refs[tid] = ref
    task = S.make_task(loop2.DOM, ref, f"{SEED}:{fam}")
    tasks.append({"id": tid, "fit": [[H.enc(x), H.enc(y)] for p in ("train", "test", "valid") for x, y in task[p]]})
sys.argv = ["l3w_worker.py", MODE]
import l3w_worker as W, l3s5_axiom as X
if flags & {"compose", "check"}:
    X.COMPOSE, X.CHECK = "compose" in flags, "check" in flags
if "share" in flags:
    import l3s4_axiom as A4, l3s6_axiom as Z6
    A4.SHARE = True; Z6.FIXMEMO = {}
if "memo" in flags:
    X.MEMO = {}


def ask(tid, v):
    try:
        return refs[tid](v)
    except Exception:
        return None


import l3s17_axiom as C17
W.BUDGET = C17.Budget(float(next((f[6:] for f in flags if f.startswith("price=")), 0)))
t0 = time.process_time()
res, lib, inv = W.session(DOM, tasks, [], ask)
cpu = time.process_time() - t0
specs = {k: r["spec"] for k, r in sorted(res.items())}
print(json.dumps({"mode": MODE, "dom": DOM, "seed": SEED, "flags": sorted(flags), "cpu": round(cpu, 2),
                  "solved": sum(1 for v in specs.values() if v), "memo_entries": len(X.MEMO) if X.MEMO is not None else None,
                  "budget": {f"{a}|{k}": v for (a, k), v in W.BUDGET.hist.items()}, "digest": hashlib.sha256(json.dumps(specs, sort_keys=True, default=str).encode()).hexdigest()[:16]}))
