"""Gates of the ABS study (results/L3/ABS_CONTRACT.md): the tools give the engine's own results. Reads shown terms only.
  python3 abs_gate.py <prefix or -> <groups,comma>        writes results/L3/abs/<prefix>gates.json; exits 1 if any gate fails"""
import contextlib, io, json, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "results/L3/abs")
import abs_cpu as P, abs_enum as E, abs_lang as L, abs_run as R
from nsub import run as N, search as Q, solve as S
from nsub.ctx import Config, Context

pre = sys.argv[1].replace("-", ""); G = sys.argv[2].split(","); r = random.Random("ABS-GATE"); res = {}
get = lambda kind, g: json.load(open(os.path.join(OUT, f"{pre}runs/{kind}_{g}.json")))


def official(P0, f):
    """nsub as it is, with its own Python enumerator, knowledge emptied before every problem"""
    S.enum_first = Q.enum_first; ctx = Context(Config(**dict(N.CONFIGS["C2c"], cpu=20.0 * f)), "wu", E.K)
    with contextlib.redirect_stdout(io.StringIO()): return N.run_stream(P0, "MLRESET", ctx)


# 1. RESET of the study = nsub without knowledge (structure at 20 s only recorded for f = 1; predictions and work at 3 s and 1 s)
ok = n = 0
for g in G:
    rows = {x["id"]: x for x in get("eval", g)[0]["rows"]}; T = r.sample(R.data(pre, g)["eval"], 6)
    for i, f in ((2, 0.15), (3, 0.05)):
        for o, t in zip(T, official(T, f)):
            n += 1; ok += ([v for _, v in t["predictions"]] or None) == rows[o["id"]]["p"][i] and t["apps"] == rows[o["id"]]["a"][i]
res["RESET = nsub without knowledge (own Python enumerator)"] = [ok, n]
# 2. learned languages: C program = plain Python version, on recorded evaluations at 1 s
ok = n = 0
for g in G:
    D = {o["id"]: o for o in R.data(pre, g)["eval"]}
    for e in get("eval", g):
        if e["arm"] not in ("ABS", "STITCH", "SHADOW1", "OTHER") or e["n"] not in (20, 80): continue
        src = get("learn", e["from"] if e["arm"] == "OTHER" else g)
        l = L.Lang([R.tup(c) for c in e["concepts"]]) if e["arm"] == "SHADOW1" else P.language(src, "STITCH" if e["arm"] == "STITCH" else "ABS", e["n"])
        for x in r.sample(e["rows"], 3):
            for enum in (E.plain, P.loop):
                a, _ = E.attempt(D[x["id"]], l, 0.05, enum=enum); n += 1; ok += (a["p"], a["a"]) == (x["p"][3], x["a"][3])
res["learned languages: C program = two Python versions"] = [ok, n]
# 3. clean snapshots: the panel in another order gives the same rows
ok = n = 0
for g in G[:4]:
    l = P.language(get("learn", g), "ABS", 80); rows = {x["id"]: x for e in get("eval", g) if (e["arm"], e["n"]) == ("ABS", 80) for x in e["rows"]}; T = R.data(pre, g)["eval"]; T = r.sample(T, 25)
    for x in R.panel(T, l): n += 1; ok += x == {**rows[x["id"]]}
res["order of the panel does not matter"] = [ok, n]
# 4. learning reproduces, and C-4's own stream is not touched by the snapshots
ok = n = 0
import l3pc_fast as F
for g in G[:4]:
    d = get("learn", g); lang, sols = L.Lang(), []
    for i, o in enumerate(R.data(pre, g)["learn"][:40]):
        E.MEMO.clear(); a, s = E.attempt(o, lang, 1.0); n += 1; ok += a == d["ABS"]["tasks"][i]
        if s: sols.append(L.Solution(*s))
        if i + 1 in R.NS: lang = L.form(sols); n += 1; ok += lang.key == L.Lang([R.tup(c) for c in d["ABS"]["snapshots"][str(i + 1)]["concepts"]]).key
    F.install(); F.MEMO.clear(); ctx = Context(Config(**N.CONFIGS["C2c"]), "wu", E.K); at = []
    with contextlib.redirect_stdout(io.StringIO()): N.run_stream(R.data(pre, g)["learn"], "ML", ctx, None, lambda *a: at.append(ctx.apps[0]))
    at.append(ctx.apps[0]); w = {e["n"]: e["work"] for e in get("law", g)}
    for k in R.NS: n += 1; ok += at[k] == w[k]
res["learning reproduces; C-4 stream as without snapshots"] = [ok, n]
json.dump(res, open(os.path.join(OUT, f"{pre}gates.json"), "w"), indent=1); print(json.dumps(res)); sys.exit(any(a != b for a, b in res.values()))
