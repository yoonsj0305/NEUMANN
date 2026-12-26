"""KNOWVAL self-checks before freezing (used development data only).  python3 knowval_check.py <pilot dir> <work dir>
1 the C tool and nsub's own enumerator give the same structure, predictions and work for every arm (NONE, OWN, SHADOW, OTHER, one item)
2 re-solving leaves the knowledge unchanged   3 the ledger adds up   4 shadows: made once, defined, unequal to their item, reproducible
5 the judge: a false signal fails, a true one passes, the zero-event rule   6 net benefit and G_life recomputed independently"""
import collections, contextlib, io, json, os, random, sys
import knowval_test as K, knowval_judge as J, l3pc_fast, l3pc_sep_test as T
from nsub import run as R, search as Q, solve as S
pilot, work = sys.argv[1:3]; res = {}; os.makedirs(work, exist_ok=True)
key = lambda z: (z["s"], z["p"], z["a"], z["k"], z["e"], z["v"], z["u"]) if z else None

# 1, 2, 4
n = same = kept = shape = 0; cache = {}
for s, f in (("REL", 0.05), ("HID59", 0.05), ("REL59", 0.15)):
    V = K.view(s); pick = set(random.Random(s).sample(range(20, len(V)), 6))
    def probe(i, o, tab, lib, meta, active):
        global n, same, kept, shape
        if i not in pick: return
        l3pc_fast.MEMO.clear(); items = [(c, lib[c]) for c in active][:8]; sh = []
        before = [(dict(g.obs), dict(g.pred), g.top) for g in T.reach([g for _, g in items])]
        for c, g in items:
            with T.borrowed([g], K.Q): h = K.shadow(c, g, 0, cache)
            if h is not None:
                sh.append((c, h)); shape += K.feat(h)[:2] == K.feat(g)[:2] and [h.obs[k] for k in sorted(g.obs)] != [g.obs[k] for k in sorted(g.obs)]
        for L in ([], items, sh, items[:1], sh[:1]):
            for cfg in ("C2c", "C5"):
                l3pc_fast.install(); a = K.solve_with(o, L, cfg, f); S.enum_first = Q.enum_first; b = K.solve_with(o, L, cfg, f); l3pc_fast.install()
                n += 1; same += key(a) == key(b)
        kept += before == [(dict(g.obs), dict(g.pred), g.top) for g in T.reach([g for _, g in items])]
        probe.m += 1; probe.h += len(sh)
    probe.m = probe.h = 0
    with contextlib.redirect_stdout(io.StringIO()): R.run_stream(V, "ML", T.context("C2c", f), None, probe)
    res[f"tasks {s}"] = [probe.m, probe.h]
res["1 tool = nsub enumerator"] = [same, n]; res["2 knowledge unchanged"] = [kept, sum(v[0] for k, v in res.items() if k.startswith("tasks"))]; res["4 shadow shape kept, values differ"] = [shape, sum(v[1] for k, v in res.items() if k.startswith("tasks"))]
c2 = {}
with contextlib.redirect_stdout(io.StringIO()):
    aud = {}; R.run_stream(K.view("REL")[:40], "ML", T.context("C2c", 0.05), aud)
again = [(K.shadow(c, g, 1, c2), K.shadow(c, g, 1, {})) for c, g in list(aud["lib"].items())[:12]]
res["4 reproducible"] = [sum((a is None and b is None) or a.obs == b.obs for a, b in again), len(again)]

# 3, 6
bad = 0; m = 0
for p in os.listdir(pilot):
    if "_C2c_" not in p or p.startswith("judgment"): continue
    x = json.load(open(os.path.join(pilot, p)))
    for r in x.get("rows", []):
        for z in (r["NONE"], r["OWN"], *r["SHADOW"], r["OTHER"]): m += 1; bad += not (0 <= z["k"] <= z["a"] and z["v"] >= 0) or (z is r["NONE"] and z["k"] != 0)
res["3 ledger consistent"] = [m - bad, m]
out = J.main("dev", pilot, "C2c"); TT = J.terms("dev")
def life(f, arm):
    sol = w = 0
    for s in TT:
        x = json.load(open(os.path.join(pilot, f"{s}_C2c_{f:g}.json"))); w += x["book"]["ML" if arm == "OWN" else "MLRESET"]["other_cpu"] / x["k"]
        for r in x["rows"]: z = r[arm]; sol += z["p"] == TT[s][r["id"]][16:30]; w += z["a"] + z["v"]
    return sol, w
L = {(f, a): life(f, a) for f in J.GRID for a in ("NONE", "OWN")}; k = json.load(open(os.path.join(pilot, "REL_C2c_1.json")))["k"]; ok = True
for f in J.JUDGED:
    b = out["B"][f"{20 * f:g}s"]; ok &= abs(b["net benefit own vs none (CPU s equivalent)"] - (L[f, "NONE"][1] - L[f, "OWN"][1]) * k) < 0.01
    h = next((g for g in J.GRID if L[g, "OWN"][0] >= L[f, "NONE"][0]), None); g = out["G_life"][f"OWN: to solve {L[f, 'NONE'][0]:g} (NONE at {20 * f:g}s)"]
    ok &= (h is None and g == "not reached") or abs(g["G_life"] - L[f, "NONE"][1] / L[h, "OWN"][1]) < 1e-3
res["6 net benefit and G_life recomputed"] = [int(ok), 1]

# 5
neg, pos = J.main("dev", pilot, "C2c", "negative"), J.main("dev", pilot, "C2c", "positive")
res["5 false signal fails K1, K1n, K2, K3a"] = [sum(not neg["met"][q] for q in list(neg["met"])[:4]), 4]
res["5 true signal passes K1, K1n; K2 unaffected"] = [int(pos["met"]["K1"]) + int(list(pos["met"].values())[1]) + int(pos["met"]["K2"] == out["met"]["K2"]), 3]
t = [((0, 0, 100, 3.0, 0.0), False), ((5, 0, 100, 3.0, None), True), ((2, 0, 100, 3.0, None), False), ((10, 5, 100, 3.0, None), True), ((9, 5, 100, 3.0, None), False), ((10, 0, 100, 3.0, -0.01), False), ((10, 0, 100, 3.0, 0.01), True), ((0, 0, 0, 3.0, None), False)]
res["5 zero-event rule"] = [sum(J.passes(*a) == b for a, b in t), len(t)]
fine = all(a == b for q, (a, b) in res.items() if not q.startswith("tasks")); res["ALL PASSED"] = fine
print(json.dumps(res, indent=1, ensure_ascii=False)); json.dump(res, open(os.path.join(work, "selfcheck.json"), "w"), indent=1, ensure_ascii=False); sys.exit(0 if fine else 1)
