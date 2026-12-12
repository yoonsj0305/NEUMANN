"""L3-SR1 dev runner (contract results/L3/L3_SR1_DEV_CONTRACT.md). Usage:
python3 l3s1_dev.py ARM dom fam seed out.json [lib.json]     ARM in B0, A, B, C, I (I = adopted (a) + (c), contract section 3)
All arms: exact state keys, merged enumerator, budgets of the contract. A: query-relative verification. B: nested IF
blocks. C: structural sketch binding with the given library (L or R); C without library == B0."""
import ast, json, os, platform, subprocess, sys, time, resource
import l3_learn as L, l3_search as LS
RUN = dict(budget=3_000_000, max_cost=14, budget2=10_000_000, max_cost2=24, n_rel=300, n_deep=3000)
POOL = dict(sP=2, sQ=1)
if __name__ == "__main__":
    arm, dom, fam, seed, out = sys.argv[1:6]
    resource.setrlimit(resource.RLIMIT_AS, (2 * 2 ** 30, 2 * 2 ** 30))
    LS.FLAGS["exact_keys"] = True
    LS.FLAGS["nested_if"] = arm == "B"
    L.FLAGS["qrel_verify"] = arm in ("A", "I", "N", "AFM")  # I = SR1-int: the adopted changes (a) + (c)
    L.FLAGS["af"] = arm == "AFM"                              # SR2: active falsification + memory tokens
    lib = []
    if arm in ("C", "I", "N", "AFM") and len(sys.argv) > 6:
        lib = [(ast.literal_eval(c[0]), c[1], c[2]) for c in json.load(open(sys.argv[6]))]
        L.FLAGS["sketch_lib"] = lib or None
    if arm in ("AFM", "N"):            # SR2 change 1 (all SR2 learner groups): oracle-free stage first, smaller caches
        L.FLAGS["stage0"] = 5_000_000
        L.MEMO_CAP = 2000
    tok_lib = []
    if arm == "AFM":
        LS.FLAGS["lib_combos"] = 24
        tok_lib = lib
    L.init(dom, **POOL)
    t0 = time.process_time()
    try:
        rec, acq = L.attempt(dom, fam, seed, tok_lib, **RUN)
    except MemoryError:
        rec, acq = {"domain": dom, "family": fam, "seed": seed, "status": "UNKNOWN (memory 2 GiB)"}, None
    rec.update({"arm": arm, "cpu_total": round(time.process_time() - t0, 2), "config": {"pools": POOL, **RUN},
                "flags": {"search": dict(LS.FLAGS), "learn": {k: (v if k != "sketch_lib" else (len(v) if v else 0))
                                                                for k, v in L.FLAGS.items()}},
                "acquired": repr(acq[0]) if acq else None,
                "env": {"python": platform.python_version(), "machine": platform.machine(),
                        "commit": subprocess.run(["git", "rev-parse", "--short=8", "HEAD"], capture_output=True, text=True).stdout.strip()}})
    json.dump(rec, open(out, "w"), indent=1, default=str)
    print("RESULT", {k: rec.get(k) for k in ("found", "accepted", "comb", "fills_P", "fills_Q", "cpu_total")}, flush=True)
