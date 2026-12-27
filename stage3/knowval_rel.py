"""K4 diagnosis (judge side, because it uses the frozen relation labels): the engine given only the active items whose source task
is directly or indirectly related to the current task. The choice is assumed; this is NOT an engine result.
  python3 knowval_rel.py <dev|main> <stream> <cfg> <outdir>      budgets 1, 3, 10, 20 s"""
import contextlib, io, json, os, sys
import knowval_test as K, knowval_judge as J
import l3pc_fast, l3pc_sep_test as T
from nsub import run as R


def main(kind, s, cfg, outdir):
    dst = os.path.join(outdir, f"REL_{s}_{cfg}.json")
    if os.path.exists(dst):
        print("related only", s, cfg, "exists, kept"); return
    D = J.terms(kind)[s]; C = J.comps(D, J.shared(D)); src = lambda c: c[1:].split("_")[0]; res = {}
    for f in (0.05, 0.15, 0.5, 1):
        rows = []

        def probe(i, o, tab, lib, meta, active):
            l3pc_fast.MEMO.clear()
            x = [(c, lib[c]) for c in active if C[src(c)] == C[o["id"]]]
            rows.append({"id": o["id"], "n": len(x), "REL": K.solve_with(o, x, cfg, f)})
        with contextlib.redirect_stdout(io.StringIO()):
            R.run_stream(K.view(s), "ML", T.context(cfg, f), None, probe)
        res[str(f)] = rows
    os.makedirs(outdir, exist_ok=True); json.dump({"stream": s, "cfg": cfg, "budgets": res}, open(dst + ".part", "w")); os.replace(dst + ".part", dst)
    print("related only", s, cfg, "done", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:5])
