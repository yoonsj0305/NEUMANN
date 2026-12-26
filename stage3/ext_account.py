"""gain = (share of problems missed although expressible) x (share of those that the concepts bring in) - (share lost), from recorded
runs only (20 s, n = 80). W and U: every problem is expressible by construction.  E: by ext_audit's evidence.
  python3 ext_account.py       -> results/L3/ext/account.json"""
import json, math, os
import ext_audit as X
R = X.load("ABS"); T = json.load(open(os.path.join(X.L3, "abs/truth.json"))); out = {}


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return [round(100 * (c - h), 1), round(100 * (c + h), 1)]


for s, N in (("W", 10), ("U", 10), ("E", 5)):
    P = {}
    for i in range(1, N + 1):
        g = f"{s}{i}"
        for e in json.load(open(os.path.join(X.L3, f"abs/runs/eval_{g}.json"))) + json.load(open(os.path.join(X.L3, f"abs/runs/law_{g}.json"))):
            for r in e["rows"]: P.setdefault((g, r["id"]), {})[e["arm"], e["n"]] = [p == T[g]["problems"][r["id"]]["judged"] for p in r["p"]]
    if s == "E":
        for e in json.load(open(os.path.join(X.L3, "abs/runs/long.json")))["panels"]:
            for r in e["rows"]: P[e["group"], r["id"]]["LONG-" + e["arm"], e["n"]] = [p == T[e["group"]]["problems"][r["id"]]["judged"] for p in r["p"]]
    n = len(P); miss = [q for q in P if not P[q]["RESET", 0][0]]; m = [q for q in miss if s != "E" or R[q[1]]["class"] in ("budget", "longer")]; rest = [q for q in miss if q not in set(m)]; o = out[s] = {"problems": n, "missed": len(miss), "missed though expressible": len(m), "share %": round(100 * len(m) / n, 1)}
    for a in [("ABS", 80), ("STITCH", 80), ("SHADOW1", 80), ("SHADOW2", 80), ("SHADOW3", 80), ("OTHER", 80), ("LAW", 80)] + ([("LONG-ABS", 640), ("LONG-SHADOW", 640)] if s == "E" else []):
        c, l = sum(P[q][a][0] for q in m), sum(P[q]["RESET", 0][0] and not P[q][a][0] for q in P); x = sum(P[q][a][0] for q in rest)
        o[f"{a[0]} {a[1]}"] = {"brought in": c, "of expressible %": round(100 * c / len(m), 1), "95%": wilson(c, len(m)), "lost": l, "lost %": round(100 * l / n, 2), "outside brought in": x, "outside": len(rest), "gain %p": round(100 * (c + x - l) / n, 2)}
    o["outside, solved by any arm at any budget"] = [q[1] for q in rest if any(any(v) for v in P[q].values())]
    print(s, json.dumps({k: v for k, v in o.items()}, ensure_ascii=False)[:1800])
json.dump(out, open(os.path.join(X.OUT, "account.json"), "w"), indent=1)
