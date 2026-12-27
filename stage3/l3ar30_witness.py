"""AR30 P1 (analysis only, AR29 C29 data): which trigger condition would keep the active-witness proofs and drop the
fruitless witness queries? Evidence before the witness = the task's fit + the queries made before the witness query.
Conditions: c1 = the evidence already contradicts some carrier permutation at its largest size (partial symmetry clue);
c2 = c1 with at least half of the permutations contradicted."""
import json, glob, os, collections
import l3equiv as EQ, l3ar25_domain as D
tup = lambda v: tuple(tup(a) for a in v) if isinstance(v, list) else v
R = "results/L3/ar29/runs"
out = collections.Counter(); rows = []
for f in glob.glob(f"{R}/*_C29.json"):
    s = os.path.basename(f).split("_")[0]
    T = {(t.name, t.generation): t for t in D.tasks_of(s)}
    for e in json.load(open(f)):
        aw = e.get("active_witness")
        if not aw:
            continue
        t = T[(e["name"], e["generation"])]
        q = tup(eval(aw["queried"]))
        tr = [(tup(x), tup(y)) for x, y in e["trace"]]
        idx = [i for i, (x, _) in enumerate(tr) if x == q]
        before = list(t._fit()) + (tr[:idx[0]] if idx else tr)
        ev = [(x, y) for x, y in before if y is not None]
        n = max((x[0] for x, _ in ev if EQ._isrel(x)), default=0)
        G = EQ.symmetry_group(ev, n) if 2 <= n <= 4 else []
        import math
        full = math.factorial(n) if n else 1
        c1 = 0 < len(G) < full
        c2 = 0 < len(G) <= full // 2
        out["tasks"] += 1; out["proofs"] += bool(aw.get("refuted"))
        for c, v in (("c1", c1), ("c2", c2)):
            out[c + "_kept"] += v; out[c + "_proofs_kept"] += v and bool(aw.get("refuted"))
        rows.append([s, e["name"], aw.get("refuted"), n, len(G), full])
res = {"counts": dict(out), "rows": rows}
json.dump(res, open("results/L3/ar30/witness_conditions.json", "w"), indent=1)
print(dict(out))
