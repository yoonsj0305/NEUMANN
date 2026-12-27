"""Formation or application? (evaluator side, analysis only; no solver run). For problems of the ABS study that the solver without
knowledge misses although a right structure in its language is known: how many operations does that structure take when written with
the learner's own library (n = 80), and how many of the learner's own solutions share a part of at least two operations with it?
  W, U: the known structure is the generator's term.  E: every right structure of ext_audit's searches, and the arms' own solutions.
  python3 ext_form.py        -> results/L3/ext/form.json"""
import ast, collections, json, os, re, sys
import abs_lang as L, abs_run as R, ext_audit as X
from nsub import supply
FIT, T = json.load(open(os.path.join(R.OUT, "fit.json"))), json.load(open(os.path.join(R.OUT, "truth.json")))
tup = lambda t: t if isinstance(t, str) else tuple(tup(x) for x in t)
lang = lambda c: L.Lang([R.tup(x) for x in c])


def const(c):
    if c == 1: return ("div", "x", "x")
    o, b = {2: ("dbl", 1), 3: ("inc", 2), 4: ("dbl", 2), 5: ("inc", 4), 6: ("dbl", 3), 7: ("dec", 8), 8: ("dbl", 4), 9: ("sq", 3), 10: ("dbl", 5), 11: ("inc", 10), 12: ("dbl", 6)}[c]
    return (o, const(b))


def base(t): return (const(int(t)) if t.isdigit() else t) if isinstance(t, str) else (t[0],) + tuple(base(c) for c in t[1:])


def inner(s):
    t = re.search(r"T\[(.*)\]", s)[1]
    while t.endswith("]"): t = t[:-1]
    return ast.literal_eval(t), s.count("R[")


def table(o, k): return X.layers(o["offset"], o["fit"], k + 1)[k]
def solution(t, o, k): return L.Solution(t, supply.observed(table(o, k))[2])


def parts(t):
    if not isinstance(t, str):
        yield t
        for c in t[1:]: yield from parts(c)


def shapes(s):
    r = set()
    for u in set(parts(s.t)):
        for p in L.patterns(u, s.env, 4):
            if L.ops(p) >= 2 and (q := L.PROBE.look(p)) is not None: r.add(q[0])
    return r


def group(g):
    """the learner's library at n = 80 and its own solutions with their parts"""
    S = json.load(open(os.path.join(R.OUT, f"runs/learn_{g}.json")))["ABS"]; at = {0: L.Lang(), **{n: lang(S["snapshots"][str(n)]["concepts"]) for n in R.NS}}
    P = {o["id"]: o for o in FIT[g]["learn"]}; own = []
    for i, t in enumerate(S["tasks"]):
        if t["s"]:
            u, k = inner(t["s"]); e = at[max(n for n in at if n <= i)].expand(u)
            if L.ops(e): own.append(shapes(solution(e, P[t["id"]], k)))
    return at, own


def written(s, lib):
    e = [x for c in lib.c for x in s.edges(c)]; return s.size(e)


def external(known):
    """right structures of the expressible misses: complete searches plus solutions of arms with concepts"""
    out, LG = [], json.load(open(os.path.join(R.OUT, "runs/long.json"))); LL = {int(n): lang(d["concepts"]) for n, d in LG["learn"]["ABS"].items()}
    for g in ("E1", "E2", "E3", "E4", "E5"):
        at, own = group(g); D = {(e["arm"], e["n"]): {r["id"]: r for r in e["rows"]} for e in json.load(open(os.path.join(R.OUT, f"runs/eval_{g}.json")))}
        D.update({("LONG", e["n"]): {r["id"]: r for r in e["rows"]} for e in LG["panels"] if e["arm"] == "ABS" and e["group"] == g})
        for o in FIT[g]["eval"]:
            a = o["id"]; J = T[g]["problems"][a]["judged"]
            if known.get(a) not in ("budget", "longer") or D["RESET", 0][a]["p"][0] == J: continue
            tabs, C = X.layers(o["offset"], o["fit"]), []
            for k in range(len(tabs)):
                C += [(t, k) for t in X.horizon(tabs[k], 5)[0]] + [(base(t), k) for t in X.horizon(tabs[k], 4, X.CONST)[0]]
            for (arm, n), rows in D.items():
                if arm in ("ABS", "LONG") and rows[a]["p"][0] == J and rows[a]["s"]:
                    u, k = inner(rows[a]["s"]); C.append(((at if arm == "ABS" else LL)[n].expand(u), k))
            best = None
            for t, k in C:
                e = X.predict(t, tabs[:k + 1], o["offset"] + 29)
                if e is None or [e[n] for n in range(o["offset"] + 16, o["offset"] + 30)] != J: continue
                s = solution(t, o, k); r = (written(s, at[80]), s.size([]), -sum(bool(shapes(s) & w) for w in own), k, repr(t))
                if best is None or r < best: best = r
            out.append({"group": g, "id": a, "class": known[a], "written": best and best[0], "base": best and best[1], "sharing own solutions": best and -best[2], "own solutions": len(own), "term": best and best[4],
                        "solved": {f"{arm} {n}": rows[a]["p"][0] == J for (arm, n), rows in D.items() if (arm, n) in (("ABS", 80), ("SHADOW1", 80), ("SHADOW2", 80), ("SHADOW3", 80), ("STITCH", 80), ("LONG", 640))}})
    return out


def synthetic(kind):
    out = []
    for i in range(1, 11):
        g = f"{kind}{i}"; at, own = group(g); D = {(e["arm"], e["n"]): {r["id"]: r for r in e["rows"]} for e in json.load(open(os.path.join(R.OUT, f"runs/eval_{g}.json")))}
        for o in FIT[g]["eval"]:
            p = T[g]["problems"][o["id"]]
            if D["RESET", 0][o["id"]]["p"][0] == p["judged"]: continue
            s = solution(tup(p["term"]), o, 1 if p["summed"] else 0)
            out.append({"group": g, "id": o["id"], "written": written(s, at[80]), "base": s.size([]), "sharing own solutions": sum(bool(shapes(s) & w) for w in own), "own solutions": len(own), "solved": {"ABS 80": D["ABS", 80][o["id"]]["p"][0] == p["judged"]}})
        print(g, len(out), flush=True)
    return out


if __name__ == "__main__":
    known = {a: r["class"] for a, r in X.load("ABS").items()}
    res = {"E": external(known), "W": synthetic("W"), "U": synthetic("U")}; json.dump(res, open(os.path.join(X.OUT, "form.json"), "w"))
    for s, rows in res.items():
        c = collections.defaultdict(lambda: [0, 0])
        for r in rows: c[r["written"]][0] += r["solved"]["ABS 80"]; c[r["written"]][1] += 1
        print(s, len(rows), "solved / all by operations written with the own library", dict(sorted(c.items(), key=lambda z: (z[0] is None, z[0] or 0))))
