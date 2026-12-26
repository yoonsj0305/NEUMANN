"""Independent recount of the ABS study: written without the judge's code. Reads the raw prediction files and the hidden terms,
recomputes every number the verdict uses and compares it with the judge's file.
  python3 abs_recount.py <prefix or -> <judge json>"""
import json, math, pathlib, sys
from fractions import Fraction
root = pathlib.Path(__file__).resolve().parent; base = root / "results/L3/abs"
pre = "" if sys.argv[1] == "-" else sys.argv[1]
k = json.loads((root / "results/L3/phaseB/ar58/calibration.json").read_text())["k_cpu_per_application"]
hidden = json.loads((base / f"{pre}truth.json").read_text()); shown = json.loads((base / f"{pre}fit.json").read_text()); cfg = json.loads((root / "abs_config.json").read_text())
judge = json.loads(pathlib.Path(sys.argv[2]).read_text()); budgets = ["20", "10", "3", "1"]
raw = {}
for g in hidden:
    for kind in ("eval", "law", "oracle"):
        p = base / f"{pre}runs/{kind}_{g}.json"
        if p.exists():
            for part in json.loads(p.read_text()): raw[g, part["arm"], part["n"]] = part
acquired = {}
for g in hidden:
    p = base / f"{pre}runs/learn_{g}.json"
    if p.exists():
        for arm, d in json.loads(p.read_text()).items():
            for n in (10, 20, 40, 80):
                w = 0
                for t in d["tasks"][:n]: w += t["a"]
                acquired[g, arm, n] = w * k + d["snapshots"][str(n)]["learning_cpu"]
bad, checked = [], 0


def eq(name, a, b, tol=0.0):
    global checked
    checked += 1
    if (a is None) != (b is None) or (a is not None and abs(a - b) > tol): bad.append((name, a, b))


def count(g, arm, n, i):
    right = wrong = 0; answers = hidden[g]["problems"]; ids = [o["id"] for o in shown[g]["eval"]]; rows = raw[g, arm, n]["rows"]
    assert [r["id"] for r in rows] == ids
    for r in rows:
        if r["p"][i] is None: continue
        if list(r["p"][i]) == list(answers[r["id"]]["judged"]): right += 1
        else: wrong += 1
    return right, wrong, sum(r["a"][i] for r in rows) * k, len(rows)


for s, o in judge.items():
    if s not in "WUE": continue
    G = o["groups"]; q, w = Fraction(str(cfg["q"][s])), Fraction(str(cfg["w"][s]))
    for name, t in o["totals"].items():
        arm, n = name.rsplit(" ", 1); n = int(n)
        for i in range(4):
            c = [count(g, arm, n, i) for g in G]
            eq((s, name, "solved", i), sum(x[0] for x in c), t["solved"][i]); eq((s, name, "wrong", i), sum(x[1] for x in c), t["wrong"][i]); eq((s, name, "cost", i), sum(x[2] for x in c), t["cost"][i], 0.51)
    for i, B in enumerate(budgets):
        d = [100 * (count(g, "ABS", 80, i)[1] - count(g, "RESET", 0, i)[1]) / count(g, "RESET", 0, i)[3] for g in G]
        eq((s, "wrong ABS-RESET", B), sum(d) / len(d), o["wrong ABS-RESET"][f"n=80 B={B}"]["mean"], 0.0051)
    for key in [x for x in o if "-" in x and " " not in x and isinstance(o[x], dict) and "n=80 B=20" in o[x]]:
        a, b = key.split("-", 1) if not key.startswith("STD") else (key, None)
        for n in (10, 20, 40, 80):
            for i, B in enumerate(budgets):
                if f"n={n} B={B}" not in o[key]: continue
                d = []
                for g in G:
                    arms = lambda z: [count(g, z, 0 if z == "RESET" else n, i)] if z != "SHADOW" else [count(g, f"SHADOW{j}", n, i) for j in ((1, 2, 3) if n == 80 else (1,))]
                    m = lambda z: sum(x[0] for x in arms(z)) / len(arms(z))
                    d.append(100 * (m(a) - m(b)) / count(g, "RESET", 0, i)[3])
                r = o[key][f"n={n} B={B}"]; eq((s, key, n, B), sum(d) / len(d), r["mean"], 0.0051); eq((s, key, n, B, "up"), sum(x > 1e-12 for x in d), r["groups_up"])
    for arm in ("ABS", "STITCH"):
        def least(g, a, n, acq):
            best = None
            for i in range(4):
                right, wrong, cost, total = count(g, a, 0 if a == "RESET" else n, i)
                if Fraction(right, total) >= q and Fraction(wrong, total) <= w:
                    c = cost + (acquired[g, a, n] if acq else 0.0); best = c if best is None or c < best else best
            return best
        for name, acq in (("eval", False), ("life", True)):
            ratio = {}
            for n in (10, 20, 40, 80):
                v = []
                for g in G:
                    x, y = least(g, "RESET", n, acq), least(g, arm, n, acq); v.append(x / y if x and y else None)
                ratio[n] = v; j = o["G"][arm][f"G_{name}({n})"]
                for g, x, y in zip(G, v, j["per_group"]): eq((s, arm, name, n, g), x, y, 0.0051)
                good = [x for x in v if x]; eq((s, arm, name, n, "gmean"), math.exp(sum(map(math.log, good)) / len(good)) if good else None, j["gmean"], 0.0051)
print(json.dumps({"numbers compared": checked, "different": len(bad), "first": [str(x) for x in bad[:8]]}, ensure_ascii=False)); sys.exit(bool(bad))
