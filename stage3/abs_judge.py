"""Judge of the ABS study (results/L3/ABS_CONTRACT.md): the only program besides abs_world.py that reads the hidden terms. Works on
the frozen prediction files.
  python3 abs_judge.py <prefix or -> [json file]
Every quantity is per group; intervals: 20,000 resamples of the groups (percentile 95%); ratios of cost as geometric means."""
import glob, json, math, os, random, statistics as st, sys
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "results/L3/abs")
K = json.load(open(os.path.join(HERE, "results/L3/phaseB/ar58/calibration.json")))["k_cpu_per_application"]
C = json.load(open(os.path.join(HERE, "abs_config.json"))); B = (20, 10, 3, 1); NS = (10, 20, 40, 80); R = 20000


def load(prefix):
    """cell[group][arm, n] = {"ok": per budget list of flags, "ans": ..., "cost": CPU-s eq per budget, "ids"}; acq[group][arm][n]"""
    T = json.load(open(os.path.join(OUT, f"{prefix}truth.json"))); cell, acq, learn = {}, {}, {}
    for f in sorted(glob.glob(os.path.join(OUT, f"{prefix}runs/*.json"))):
        if os.path.basename(f) == "long.json": continue
        kind, g = os.path.basename(f)[:-5].split("_"); D = json.load(open(f)); J = T[g]["problems"]
        if kind == "learn":
            for arm, d in D.items():
                acq.setdefault(g, {})[arm] = {int(n): s["work"] * K + s["learning_cpu"] for n, s in d["snapshots"].items()}
                learn.setdefault(g, {})[arm] = {"ok": [t["p"] == J[t["id"]]["judged"] for t in d["tasks"]], "ans": [t["p"] is not None for t in d["tasks"]], "a": [t["a"] * K for t in d["tasks"]],
                                                "cpu": d["snapshots"]["80"]["learning_cpu"], "size": {int(n): len(s["concepts"]) for n, s in d["snapshots"].items()},
                                                "hidden": hidden(T[g]["library"], d["snapshots"]) if T[g]["library"] else None}
            continue
        for e in D:
            c = cell.setdefault(g, {})[e["arm"], e["n"]] = {"ids": [r["id"] for r in e["rows"]], "ok": [[r["p"][i] == J[r["id"]]["judged"] for r in e["rows"]] for i in range(4)],
                "ans": [[r["p"][i] is not None for r in e["rows"]] for i in range(4)], "unk": [sum(r["unk"][i] is not None for r in e["rows"]) for i in range(4)],
                "cost": [sum(r["a"][i] for r in e["rows"]) * K for i in range(4)]}
            if e["arm"] == "LAW": acq.setdefault(g, {}).setdefault("LAW", {})[e["n"]] = e["work"] * K
    return T, cell, acq, learn


def hidden(H, snaps):
    """how many of the hidden concepts with at most two holes were learned exactly (as functions, holes in any order), by n"""
    from abs_lang import PROBE
    from abs_run import tup
    want = [PROBE.raw(c["body"]) for c in map(tup, H) if c["arity"] <= 2]
    return {int(n): [sum(w in [PROBE.raw(c["body"]) for c in map(tup, s["concepts"])] for w in want), len(want)] for n, s in snaps.items()}


def boot(x, f=st.mean, seed="ABS"):
    r = random.Random(seed); n = len(x); v = sorted(f([x[r.randrange(n)] for _ in range(n)]) for _ in range(R))
    return v[int(0.025 * R)], v[int(0.975 * R) - 1]


gm = lambda x: math.exp(st.mean(math.log(v) for v in x))


def diff(G, a, b, i):
    """solved a - b in percentage points over groups at budget i; a, b: functions group -> list of flag lists (averaged)"""
    d = []
    for g in G:
        A, Bb = a(g), b(g); n = len(A[0]); d.append(100 * (st.mean(sum(x) for x in A) - st.mean(sum(x) for x in Bb)) / n)
    lo, hi = boot(d)
    return {"mean": round(st.mean(d), 2), "ci": [round(lo, 2), round(hi, 2)], "groups_up": sum(x > 0 for x in d), "groups": len(d), "per_group": [round(x, 1) for x in d]}


def main(prefix, dst=None):
    T, cell, acq, learn = load(prefix); res = {}
    f = lambda arm, n, i: (lambda g: [cell[g][arm, n]["ok"][i]])
    sh = lambda n, i: (lambda g: [cell[g][f"SHADOW{j}", n]["ok"][i] for j in ((1, 2, 3) if n == 80 else (1,))])       # three draws at n = 80
    for s in "WUE":
        G = [g for g in sorted(cell, key=lambda g: (g[0], int(g[1:]))) if g[0] == s and ("ABS", 80) in cell[g]]
        if not G: continue
        o = res[s] = {"groups": G, "problems": [len(cell[g]["RESET", 0]["ids"]) for g in G]}; q, w = C["q"][s], C["w"][s]
        arms = [("RESET", 0), ("STD-RESET", 0)] + [(a, n) for a in ("ABS", "STITCH", "SHADOW1", "SHADOW2", "SHADOW3", "OTHER", "STD-ABS", "LAW") for n in NS] + [("ORACLE", 80)]
        o["totals"] = {f"{a} {n}": {"solved": [sum(sum(cell[g][a, n]["ok"][i]) for g in G) for i in range(4)], "wrong": [sum(sum(cell[g][a, n]["ans"][i]) - sum(cell[g][a, n]["ok"][i]) for g in G) for i in range(4)],
                                    "unknown": [sum(cell[g][a, n]["unk"][i] for g in G) for i in range(4)], "cost": [round(sum(cell[g][a, n]["cost"][i] for g in G)) for i in range(4)]}
                       for a, n in arms if all((a, n) in cell[g] for g in G)}
        o["learning"] = {a: {"solved": sum(sum(learn[g][a]["ok"]) for g in G), "wrong": sum(sum(learn[g][a]["ans"]) - sum(learn[g][a]["ok"]) for g in G), "work": round(sum(sum(learn[g][a]["a"]) for g in G)), "learning_cpu": round(sum(learn[g][a]["cpu"] for g in G), 1),
                             "concepts": {n: [learn[g][a]["size"][n] for g in G] for n in NS}, "hidden concepts learned": {n: [sum(learn[g][a]["hidden"][n][0] for g in G), sum(learn[g][a]["hidden"][n][1] for g in G)] for n in NS} if learn[G[0]][a]["hidden"] else None} for a in ("RESET", "ABS", "STITCH")}
        o["ABS-RESET"] = {f"n={n} B={b}": diff(G, f("ABS", n, i), f("RESET", 0, i), i) for n in NS for i, b in enumerate(B)}
        o["ABS-SHADOW"] = {f"n={n} B={b}": diff(G, f("ABS", n, i), sh(n, i), i) for n in NS for i, b in enumerate(B)}
        o["ABS-OTHER"] = {f"n=80 B={b}": diff(G, f("ABS", 80, i), f("OTHER", 80, i), i) for i, b in enumerate(B)}
        o["OTHER-RESET"] = {f"n=80 B={b}": diff(G, f("OTHER", 80, i), f("RESET", 0, i), i) for i, b in enumerate(B)}
        o["SHADOW-RESET"] = {f"n={n} B={b}": diff(G, sh(n, i), f("RESET", 0, i), i) for n in NS for i, b in enumerate(B)}
        o["ABS-STITCH"] = {f"n={n} B={b}": diff(G, f("ABS", n, i), f("STITCH", n, i), i) for n in NS for i, b in enumerate(B)}
        o["STITCH-RESET"] = {f"n={n} B={b}": diff(G, f("STITCH", n, i), f("RESET", 0, i), i) for n in NS for i, b in enumerate(B)}
        if all(("LAW", 80) in cell[g] for g in G):
            o["ABS-LAW"] = {f"n={n} B={b}": diff(G, f("ABS", n, i), f("LAW", n, i), i) for n in NS for i, b in enumerate(B)}
            o["LAW-RESET"] = {f"n={n} B={b}": diff(G, f("LAW", n, i), f("RESET", 0, i), i) for n in NS for i, b in enumerate(B)}
        wr = lambda arm, n, i: (lambda g: [[x and not y for x, y in zip(cell[g][arm, n]["ans"][i], cell[g][arm, n]["ok"][i])]])
        o["wrong ABS-RESET"] = {f"n=80 B={b}": diff(G, wr("ABS", 80, i), wr("RESET", 0, i), i) for i, b in enumerate(B)}
        # strict preservation against RESET at the same budget
        o["strict"] = {a: {f"n={n} B={b}": {"lost": sum(sum(x and not y for x, y in zip(cell[g]["RESET", 0]["ok"][i], cell[g][a, n]["ok"][i])) for g in G),
                                            "new_wrong": sum(sum(an and not y and not (ra and not rk) for an, y, ra, rk in zip(cell[g][a, n]["ans"][i], cell[g][a, n]["ok"][i], cell[g]["RESET", 0]["ans"][i], cell[g]["RESET", 0]["ok"][i])) for g in G)}
                           for n in NS for i, b in enumerate(B)} for a in ("ABS", "STITCH")}

        def star(g, arm, n, life):
            """least cost over the budgets that reach the target quality; None if no budget does"""
            c = cell[g][arm, n]; m = len(c["ids"]); base = 0.0
            if life: base = acq[g]["RESET" if arm == "RESET" else arm.replace("STD-", "")][life]
            v = [(c["cost"][i] + base, b) for i, b in enumerate(B) if sum(c["ok"][i]) >= q * m and sum(c["ans"][i]) - sum(c["ok"][i]) <= w * m]
            return min(v) if v else None
        o["target"] = {"q": q, "w": w}; o["G"] = {}
        for a in ("ABS", "STITCH", "STD-ABS") + (("LAW",) if all(("LAW", 80) in cell[g] for g in G) else ()):
            t = {}; ref = "STD-RESET" if a == "STD-ABS" else "RESET"
            for name in ("eval", "life"):
                X = {}
                for n in NS if a != "STD-ABS" else (80,):
                    r = [(star(g, ref, 0, n if name == "life" else 0) if ref == "RESET" else star(g, ref, 0, 0), star(g, a, n, n if name == "life" else 0)) for g in G]
                    if a == "STD-ABS" and name == "life": continue
                    v = [x[0] / y[0] if x and y else None for x, y in r]; X[n] = v; ok = [x for x in v if x]
                    t[f"G_{name}({n})"] = {"defined": f"{len(ok)}/{len(G)}", "gmean": round(gm(ok), 2) if ok else None, "ci": [round(x, 2) for x in boot(ok, gm)] if len(ok) == len(G) else None, "per_group": [round(x, 2) if x else None for x in v],
                                           "budgets": [[x and x[1], y and y[1]] for x, y in r]}
                if name == "life":                         # against a baseline that never processes the learning problems
                    v = [(lambda x, y: x[0] / y[0] if x and y else None)(star(g, ref, 0, 0), star(g, a, 80, 80)) for g in G]; ok = [x for x in v if x]
                    t["G_cold(80)"] = {"defined": f"{len(ok)}/{len(G)}", "gmean": round(gm(ok), 2) if ok else None, "ci": [round(x, 2) for x in boot(ok, gm)] if len(ok) == len(G) else None, "per_group": [round(x, 2) if x else None for x in v]}
                if X and all(X.get(10, [None])) and all(X[80]):
                    v = [x / y for x, y in zip(X[80], X[10])]
                    t[f"G_{name}(80)/G_{name}(10)"] = {"gmean": round(gm(v), 2), "ci": [round(x, 2) for x in boot(v, gm)], "groups_up": sum(x > 1 for x in v), "per_group": [round(x, 2) for x in v]}
            o["G"][a] = t
        both = lambda key: all(o[key][f"n=80 B={b}"]["ci"][0] > 0 and o[key][f"n=80 B={b}"]["groups_up"] >= 0.8 * len(G) for b in (3, 20))

        def growth(a):
            t = o["G"][a]; need = [t[f"G_{x}({n})"] for x in ("eval", "life") for n in (40, 80)] + [t["G_eval(10)"]]
            if any(x["gmean"] is None or x["defined"].split("/")[0] != x["defined"].split("/")[1] for x in need): return "미정(목표 미도달)"
            z = t["G_eval(80)/G_eval(10)"]
            return "예" if all(x["gmean"] > 1 for x in need[:4]) and t["G_eval(80)"]["ci"][0] > 1 and z["ci"][0] > 1 and z["groups_up"] >= 0.8 * len(G) else "아니오"
        A5 = all(o["wrong ABS-RESET"][f"n=80 B={b}"]["ci"][1] <= C["wrong_margin"] for b in (3, 20))
        o["verdict"] = {"A5 wrong answers not above RESET + margin (3 s and 20 s)": A5, "A1 ABS > RESET (3 s and 20 s)": both("ABS-RESET"), "A2 ABS > SHADOW and ABS > OTHER (3 s and 20 s)": both("ABS-SHADOW") and both("ABS-OTHER"), "A4 growth, ABS": growth("ABS"), "growth, STITCH": growth("STITCH")}
        o["verdict"]["ABS against STITCH"] = {f"B={b}": ("우위" if o["ABS-STITCH"][f"n=80 B={b}"]["ci"][0] > 0 else "열위" if o["ABS-STITCH"][f"n=80 B={b}"]["ci"][1] < 0 else "구별 안 됨") for b in B}
    if "W" in res and "U" in res:
        did = {}
        for i, b in enumerate(B):
            a, u = res["W"]["ABS-RESET"][f"n=80 B={b}"]["per_group"], res["U"]["ABS-RESET"][f"n=80 B={b}"]["per_group"]; r = random.Random("ABS-DID")
            v = sorted(st.mean(r.choice(a) for _ in a) - st.mean(r.choice(u) for _ in u) for _ in range(R)); did[f"B={b}"] = {"mean": round(st.mean(a) - st.mean(u), 2), "ci": [round(v[int(0.025 * R)], 2), round(v[int(0.975 * R) - 1], 2)]}
        res["A3 W - U"] = did; res["W"]["verdict"]["A3 shared structure is the cause (3 s and 20 s)"] = all(did[f"B={b}"]["ci"][0] > 0 for b in (3, 20))
    for s in res:
        if "verdict" in res[s]:
            v = res[s]["verdict"]; need = [v["A1 ABS > RESET (3 s and 20 s)"], v["A2 ABS > SHADOW and ABS > OTHER (3 s and 20 s)"], v["A5 wrong answers not above RESET + margin (3 s and 20 s)"]] + ([v["A3 shared structure is the cause (3 s and 20 s)"]] if "A3 shared structure is the cause (3 s and 20 s)" in v else [])
            v["ANSWER"] = "아니오" if not all(need) or v["A4 growth, ABS"] == "아니오" else "예" if v["A4 growth, ABS"] == "예" else "미정"
    f = os.path.join(OUT, f"{prefix}runs/long.json")
    if os.path.exists(f):
        D = json.load(open(f)); o = res["LONG"] = {}; J = lambda x: T[x["group"]]["problems"]; tot = {}
        for x in D["panels"]:
            t = tot.setdefault((x["arm"], x["n"]), {"solved": [0] * 4, "wrong": [0] * 4, "cost": [0.0] * 4, "per_group": {}})
            for i in range(4):
                s_ = sum(r["p"][i] == J(x)[r["id"]]["judged"] for r in x["rows"]); t["solved"][i] += s_; t["wrong"][i] += sum(r["p"][i] is not None for r in x["rows"]) - s_; t["cost"][i] += sum(r["a"][i] for r in x["rows"]) * K
                if i == 0: t["per_group"][x["group"]] = s_
        for (a, n), t in sorted(tot.items(), key=lambda z: (z[0][0], z[0][1])): o[f"{a} {n}"] = {**t, "cost": [round(c) for c in t["cost"]], **({"concepts": len(D["learn"][a][str(n)]["concepts"]), "solutions": D["learn"][a][str(n)]["solutions"], "learning_cpu": D["learn"][a][str(n)]["learning_cpu"]} if a in D["learn"] else {})}
    if dst: json.dump(res, open(dst, "w"), ensure_ascii=False, indent=1)
    return res


def show(res):
    for s in "WUE":
        if s not in res: continue
        o = res[s]; print(f"\n===== {s}: groups {len(o['groups'])}, problems {sum(o['problems'])}; budgets 20 / 10 / 3 / 1 s")
        for k, t in o["totals"].items(): print(f"{k:14s} solved {t['solved']} wrong {t['wrong']} unknown {t['unknown']} cost {t['cost']}")
        print("learning", {a: {k: v for k, v in d.items()} for a, d in o["learning"].items()})
        for k in ("ABS-RESET", "ABS-SHADOW", "ABS-OTHER", "SHADOW-RESET", "OTHER-RESET", "ABS-STITCH", "STITCH-RESET", "ABS-LAW", "LAW-RESET"):
            if k in o: print(k, "; ".join(f"{c}: {d['mean']:+.1f} [{d['ci'][0]:+.1f}, {d['ci'][1]:+.1f}] {d['groups_up']}/{d['groups']}" for c, d in o[k].items() if c.startswith(("n=80", "n=10 "))))
        print("wrong ABS-RESET (percentage points)", {c: (d["mean"], d["ci"]) for c, d in o["wrong ABS-RESET"].items()})
        print("strict", {a: {c: (x["lost"], x["new_wrong"]) for c, x in d.items() if c.startswith("n=80")} for a, d in o["strict"].items()})
        print("target", o["target"])
        for a, t in o["G"].items():
            for k, x in t.items(): print("  ", a, k, {y: z for y, z in x.items() if y != "budgets"})
        print("VERDICT", json.dumps(o["verdict"], ensure_ascii=False))
    if "LONG" in res:
        print("\n===== LONG (record): one external stream of 640 problems, all E panels; solved at 20 / 10 / 3 / 1 s")
        for k, v in res["LONG"].items(): print(k, v)
    if "A3 W - U" in res: print("\nW - U at n = 80", res["A3 W - U"])


if __name__ == "__main__":
    p = sys.argv[1].replace("-", ""); show(main(p, sys.argv[2] if len(sys.argv) > 2 else None))
