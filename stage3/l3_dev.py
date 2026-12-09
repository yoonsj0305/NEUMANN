"""L3-SR0 dev runner: one (domain, family, seed) attempt per call, JSON out. Usage:
python3 l3_dev.py dom fam seed out.json [lib.json]"""
import json, sys, time, resource
import l3_learn as L
CFG = {"nat": dict(sP=2, sQ=1), "list": dict(sP=2, sQ=1), "rel": dict(sP=2, sQ=1)}
RUN = dict(budget=3_000_000, max_cost=14, budget2=10_000_000, max_cost2=24, n_rel=300, n_deep=3000)
if __name__ == "__main__":
    dom, fam, seed, out = sys.argv[1:5]
    import ast
    def tup(z):
        return tuple(tup(a) for a in z) if isinstance(z, list) else z
    raw = json.load(open(sys.argv[5])) if len(sys.argv) > 5 else []
    lib = [(ast.literal_eval(c[0]) if isinstance(c[0], str) else tup(c[0]), c[1], c[2]) for c in raw]
    resource.setrlimit(resource.RLIMIT_AS, (2 * 2 ** 30, 2 * 2 ** 30))
    L.init(dom, **CFG[dom])
    t0 = time.process_time()
    try:
        rec, acq = L.attempt(dom, fam, seed, lib, **RUN)
    except MemoryError:
        rec, acq = {"domain": dom, "family": fam, "seed": seed, "status": "RESOURCE_LIMIT"}, None
    rec["cpu_total"] = round(time.process_time() - t0, 2)
    rec["config"] = {"pools": CFG[dom], **RUN}
    rec["acquired"] = repr(acq[0]) if acq else None
    json.dump(rec, open(out, "w"), indent=1, default=str)
    print("RESULT", {k: rec.get(k) for k in ("found", "accepted", "comb", "fills_P", "fills_Q", "cpu_total")}, flush=True)
