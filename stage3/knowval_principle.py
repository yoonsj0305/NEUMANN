"""KNOWVAL section 9, principle analysis: which stored items helped and which did not. No new run: it reads the recorded offers of
single items (runs/<stream>_C2c_<factor>.json) and the task data. Exploratory; the result is a hypothesis.
  python3 knowval_principle.py <runs dir>            prints tables, writes results/L3/knowval/principle.json"""
import collections, json, math, os, re, statistics as st, sys
import knowval_judge as J
HERE = os.path.dirname(os.path.abspath(__file__)); D = sys.argv[1]
TT = J.terms("main"); REL = {s: J.shared(v) for s, v in TT.items()}; COMP = {s: J.comps(TT[s], REL[s]) for s in TT}; src = lambda c: c[1:].split("_")[0]; out = {}


def table(o, c, first):
    """observed values behind an item, as far as they can be read off without a run: a law's own terms; a formed item of a solution
    that starts with differences"""
    v = TT[o][src(c)][:16]
    return v if c[0] == "L" else [b - a for a, b in zip(v, v[1:])] if first.get(src(c), "").startswith("R[r1") and c.endswith("_0") else None


for f in (0.15, 1):
    E = []
    for s in TT:
        x = json.load(open(os.path.join(D, f"{s}_C2c_{f:g}.json"))); sol = {r["id"]: r["OWN"]["s"] or "" for r in x["rows"]}; depth, same = {}, collections.Counter()
        def dep(t):
            if t not in depth: depth[t] = 0; depth[t] = 1 + max([dep(src(c)) for c in re.findall(r"z=([LF]A\w+)", sol.get(t, ""))] or [0])
            return depth[t]
        for c in x["items"]:
            t = table(s, c, sol)
            if t: same[tuple(t[:12])] += 1
        for r in x["rows"]:
            truth = TT[s][r["id"]][16:30]; ok = lambda z: z["p"] == truth; n = r["NONE"]
            for c, o, sh, _ in r["one"]:
                if any(z is None for z in sh): continue                    # no three shadows: left out, as in the judge
                h = lambda z: ok(z) and (not ok(n) or z["a"] < 0.5 * n["a"]); i = x["items"][c]; t = table(s, c, sol)
                E.append({"stream": s, "task": r["id"], "item": c, "rel": frozenset((r["id"], src(c))) in REL[s], "ind": COMP[s][r["id"]] == COMP[s][src(c)], "help": h(o), "new": ok(o) and not ok(n), "harm": ok(n) and not ok(o), "sh": sum(map(h, sh)) / len(sh),
                          "size": i["size"], "self": i["selfref"], "dl": i["dl"], "law": c[0] == "L", "depth": dep(src(c)), "same": same[tuple(t[:12])] if t else None,
                          "growth": math.log2(1 + t[-1]) if t else None, "constant": len(set(t)) <= 2 if t else None})
    o = out[f"{20 * f:g} s"] = {"offers": len(E)}
    for name, keep in (("related", [e for e in E if e["rel"]]), ("unrelated", [e for e in E if not e["rel"] and not e["ind"]])):
        H = [e for e in keep if e["help"]]; q = o[name] = {"offers": len(keep), "helped": len(H), "newly solved": sum(e["new"] for e in keep), "lost": sum(e["harm"] for e in keep), "shadow help rate %": round(100 * st.mean(e["sh"] for e in keep), 3) if keep else None}
        if not keep: continue
        by = collections.Counter(e["item"] for e in H); q["items offered"] = len({e["item"] for e in keep}); q["items that ever helped"] = len(by); q["share of help from the 10 best items %"] = round(100 * sum(v for _, v in by.most_common(10)) / max(1, len(H)), 1); q["best"] = by.most_common(6)
        tab = q["help rate % (offers) by"] = {}
        for k, bins in (("size", (1, 2, 3, 5, 99)), ("dl", (60, 100, 150, 250, 9999)), ("depth", (1, 2, 99)), ("growth", (3, 6, 10, 20, 99)), ("same", (1, 2, 99)), ("self", None), ("law", None), ("constant", None)):
            g = collections.defaultdict(list)
            for e in keep:
                if e[k] is None: continue
                g[e[k] if bins is None else next(f"<={b}" for b in bins if e[k] <= b)].append(e)
            tab[k] = {str(z): f"{100 * st.mean(e['help'] for e in v):.2f} / shadow {100 * st.mean(e['sh'] for e in v):.2f} ({len(v)})" for z, v in sorted(g.items(), key=lambda t: str(t[0]))}
json.dump(out, open(os.path.join(HERE, "results/L3/knowval/principle.json"), "w"), indent=1, ensure_ascii=False)
for b, o in out.items():
    for n in ("related", "unrelated"):
        q = o[n]; print(b, n, {k: v for k, v in q.items() if not k.startswith("help rate")})
        for k, v in q.get("help rate % (offers) by", {}).items(): print("    ", k, v)
