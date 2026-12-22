"""Independent recount of KNOWVAL (written without the judge's code; the relation is found by direct comparison of all pairs).
  python3 recount.py        compares with runs/judgment_C2c.json"""
import json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); S3 = os.path.join(H, "../../..")
fit, truth = json.load(open(S3 + "/results/L3/sep/sep_fit.json")), json.load(open(S3 + "/results/L3/sep/sep_truth.json"))
J = json.load(open(H + "/runs/judgment_C2c.json")); bad, n = [], 0


def same(name, a, b, tol=0.00051):
    global n
    n += 1
    if abs(a - b) > tol: bad.append((name, a, b))


full = {s: {o["id"]: o["fit"] + t["judged"] for o, t in zip(fit[s], truth[s])} for s in fit}; rel, comp = {}, {}
for s, D in full.items():
    tab = {}
    for a, v in D.items():
        d1 = [y - x for x, y in zip(v, v[1:])]; d2 = [y - x for x, y in zip(d1, d1[1:])]; tab[a] = (v, d1, d2)
    ids = sorted(D); R = set(); first = {}
    for a in ids:                                                     # places where a table (from start 0-2) begins with the same three values
        for i in range(3):
            for p in range(3): first.setdefault(tuple(tab[a][i][p:p + 3]), []).append((a, i, p))
    for L in first.values():
        for x in range(len(L)):
            for y in range(x + 1, len(L)):
                (a, i, p), (b, j, q) = L[x], L[y]
                if a == b or (i == 0 and j == 0): continue
                u, w = tab[a][i], tab[b][j]
                if min(u) < 0 or min(w) < 0: continue                 # tables of non-negative values, as defined
                m = min(len(u) - p, len(w) - q)
                if m >= 20 and u[p:p + m] == w[q:q + m] and len(set(u[p:p + 12])) >= 4: R.add((a, b)); R.add((b, a))
    rel[s] = R; up = {a: a for a in ids}
    def root(a):
        while up[a] != a: a = up[a]
        return a
    for a, b in R: up[root(a)] = root(b)
    comp[s] = {a: root(a) for a in ids}
for f, b in ((0.05, "1s"), (0.15, "3s"), (0.5, "10s"), (1, "20s")):
    tot = {}; sh = 0; cnt = {}
    for s in full:
        x = json.load(open(f"{H}/runs/{s}_C2c_{f:g}.json"))
        for r in x["rows"]:
            t = full[s][r["id"]][16:30]
            ok = lambda z: z["p"] == t
            for a in ("NONE", "OWN", "OTHER"): c = tot.setdefault(a, [0, 0]); c[0] += ok(r[a]); c[1] += r[a]["p"] is not None and not ok(r[a])
            sh += sum(ok(z) for z in r["SHADOW"])
            if b not in ("3s", "20s"): continue
            helps = lambda z: ok(z) and (not ok(r["NONE"]) or z["a"] < 0.5 * r["NONE"]["a"])
            for k, (c, o, q, _) in enumerate(r["one"]):
                if None in q: continue
                a = c[1:].split("_")[0]; near = (r["id"], a) in rel[s]
                kinds = ["related", "related, by the defining identity" if r["ident"][k][0] is not None else "related, not by the defining identity"] if near else ["indirect"] if comp[s][a] == comp[s][r["id"]] else ["unrelated"]
                for kind in kinds:
                    e = cnt.setdefault(kind, [0, 0, 0]); e[0] += 1; e[1] += helps(o); e[2] += sum(map(helps, q)) / 3
    L = J["B"][b]["ledger (operation applications)"]
    for a in tot: same((b, a, "solved"), tot[a][0], L[a]["solved"]); same((b, a, "wrong"), tot[a][1], L[a]["wrong"])
    same((b, "SHADOW solved"), sh / 3, L["SHADOW"]["solved"], 0.01)
    for kind, e in cnt.items():
        d = J["A"]; key = f"{b} {kind}"
        same((key, "offers"), e[0], d[key + " offers"] if key + " offers" in d else d[key]["offers"]); g = lambda q: d[key][q] if key in d else d[f"{key} {q}"]
        same((key, "own %"), 100 * e[1] / e[0], g("own %")); same((key, "shadow %"), 100 * e[2] / e[0], g("shadow %"))
    got, own, none = [0, 0], 0, 0
    for s in full:
        R = {r["id"]: r["REL"] for r in json.load(open(f"{H}/runs/REL_{s}_C2c.json"))["budgets"][f"{f:g}"]}
        for r in json.load(open(f"{H}/runs/{s}_C2c_{f:g}.json"))["rows"]:
            z = R[r["id"]]; got[0] += z["p"] == full[s][r["id"]][16:30]; got[1] += z["a"]; own += r["OWN"]["a"]; none += r["NONE"]["a"]
    C = J["C (diagnosis: ideal choice)"][b]; same((b, "related only, solved"), got[0], C["solved none / all / related only"][2]); same((b, "work related only / all"), got[1] / own, C["work related only / all"]); same((b, "work related only / none"), got[1] / none, C["work related only / none"])
print(json.dumps({"numbers compared": n, "different": len(bad), "first": [str(v) for v in bad[:8]], "relation pairs": {s: len(r) // 2 for s, r in rel.items()}}))
