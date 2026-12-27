"""Exploratory (after the verdict, no new problems, no new run of the panel): does the shortening of the learner's own solutions
predict the gain on unseen problems? For every group and n the learning stream is replayed (deterministic) and the code length of its
own solutions before and after concept formation is compared with the recorded panel.
  python3 abs_predict.py        writes results/L3/abs/predict.json"""
import json, os, statistics as st
import abs_enum as E, abs_judge as J, abs_lang as L, abs_run as R
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "results/L3/abs")
T, cell, acq, learn = J.load(""); rows = []
for g in cell:
    lang, sols = L.Lang(), []
    ref = json.load(open(os.path.join(OUT, f"runs/learn_{g}.json")))["ABS"]
    for i, o in enumerate(R.data("", g)["learn"]):
        E.MEMO.clear(); r, s = E.attempt(o, lang, 1.0); assert r == ref["tasks"][i]
        if s: sols.append(L.Solution(*s))
        if i + 1 in R.NS:
            d = {}; lang = L.form(sols, detail=d); n = i + 1; m = len(cell[g]["RESET", 0]["ids"]); q = sum(L.ops(x.t) > 0 for x in sols)
            gain = [100 * (sum(cell[g]["ABS", n]["ok"][k]) - sum(cell[g]["RESET", 0]["ok"][k])) / m for k in range(4)]
            rows.append({"group": g, "n": n, "solutions": q, "bits before": round(d["bits_before"], 1), "bits after": round(d["bits_after"], 1), "saved per solution": round((d["bits_before"] - d["bits_after"]) / max(1, q), 3), "gain 20/10/3/1 s": [round(x, 1) for x in gain]})
    print(g, [(x["n"], x["saved per solution"], x["gain 20/10/3/1 s"][2]) for x in rows[-4:]], flush=True)


def rank(v):
    s = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and v[s[j + 1]] == v[s[i]]: j += 1
        for k in range(i, j + 1): r[s[k]] = (i + j) / 2
        i = j + 1
    return r


cor = lambda x, y: st.correlation(x, y) if len(set(x)) > 1 and len(set(y)) > 1 else None
out = {"rows": rows, "correlation": {}}
for name, keep in (("all", lambda x: True), ("W", lambda x: x["group"][0] == "W"), ("U", lambda x: x["group"][0] == "U"), ("n = 80 only", lambda x: x["n"] == 80)):
    X = [x for x in rows if keep(x)]; a = [x["saved per solution"] for x in X]
    out["correlation"][name] = {"points": len(X), **{f"{b} s": [round(cor(a, [x["gain 20/10/3/1 s"][k] for x in X]), 2), round(cor(rank(a), rank([x["gain 20/10/3/1 s"][k] for x in X])), 2)] for k, b in ((0, 20), (2, 3))}}
print(json.dumps(out["correlation"])); json.dump(out, open(os.path.join(OUT, "predict.json"), "w"), indent=1)
