"""Regression test: concept numbers in the enumerator (found 2026-12-23, results/L3/causes/).
The frozen labs_enum.c writes a concept with one hole as 40+i and one with two holes as 60+i. From the 21st one-hole concept on the numbers meet.
  1 the defect is real      the frozen tool, given 21 one-hole concepts, does not return the right term
  2 the wide tool is right  same question, right term; and equal to the frozen tool on languages below the limit
  3 judged runs are safe    no language of the ABS records has more than 20 one-hole concepts
python3 abs_code_collision_test.py [folder with the unpacked runs.tar.gz]      (in stage3/, PYTHONHASHSEED=0)"""
import glob, json, os, random, sys, tarfile, tempfile
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results/L3/failev"))      # the copy with wider numbers lives there
import abs_enum as A, abs_enum_wide as B, abs_lang as L
HERE = os.path.dirname(os.path.abspath(__file__)); LIMIT = 20


def many(n):
    """n different one-hole concepts, the last one far from every short term"""
    out = []
    for i in range(n):
        t = "#0"
        for b in format(i + 40, "b"): t = ("inc", ("dbl", t)) if b == "1" else ("dbl", t)
        out.append({"arity": 1, "body": ("mod", ("sq", t), ("add", t, ("inc", ("inc", "x"))))})
    return out


def ask(tool, lang, term):
    """a table that the term generates; the tool must return a term with the same values"""
    n = 13; r = random.Random(3); lv = {k: tuple(r.randint(2, 60) for _ in range(n)) for k in L.LEAVES}
    ys = tuple(tool.ev(lang.expand(term), {k: lv[k][i] for k in lv}) for i in range(n)); c = tool.context(1.0); c.lang = lang; tool.MEMO.clear()
    t = tool.enum_first(lv, ys, c, 1e18, 1)
    return t is not None and tuple(tool.ev(lang.expand(t), {k: lv[k][i] for k in lv}) for i in range(n)) == ys


def main(folder=None):
    ok = True; say = lambda name, good, more="": print("PASS" if good else "FAIL", name, more)
    L20, L21 = L.Lang(many(LIMIT)), L.Lang(many(LIMIT + 1))
    good = ask(A, L20, ("c19", "r2")); say("frozen tool, 20 one-hole concepts, the last one is used", good); ok &= good
    try: hit = ask(A, L21, ("c20", "r2")); how = "returned a wrong term" if not hit else "no defect"
    except (IndexError, TypeError, KeyError) as e: hit, how = False, type(e).__name__
    say("frozen tool, 21: the known defect appears", not hit, how); ok &= not hit
    good = ask(B, L21, ("c20", "r2")) and ask(B, L.Lang(many(40)), ("c39", "r1")); say("wide tool, 21 and 40", good); ok &= good
    tmp = None
    if folder is None:
        tmp = tempfile.TemporaryDirectory(); folder = tmp.name
        with tarfile.open(os.path.join(HERE, "results/L3/abs/runs.tar.gz")) as z: z.extractall(folder, filter="data")
    top = {}; seen = 0
    def walk(x, where):
        nonlocal seen
        if isinstance(x, dict):
            c = x.get("concepts")
            if isinstance(c, list) and c and isinstance(c[0], dict):
                seen += 1; k = [sum(q["arity"] == a for q in c) for a in (0, 1, 2)]; top[where] = [max(a, b) for a, b in zip(top.get(where, [0, 0, 0]), k)]
            for v in x.values(): walk(v, where)
        elif isinstance(x, list):
            for v in x: walk(v, where)
    files = glob.glob(os.path.join(folder, "**", "*.json"), recursive=True)
    for f in files: walk(json.load(open(f)), os.path.basename(f).split("_")[0].split(".")[0])
    good = seen > 0 and max(v[1] for v in top.values()) <= LIMIT; say("judged records: one-hole concepts at most 20", good, f"{len(files)} files, {seen} languages, largest number with 0/1/2 holes {top}"); ok &= good
    fit = json.load(__import__("gzip").open(os.path.join(HERE, "results/L3/abs/fit.json.gz"))); n = bad = 0
    f = lambda t: t if isinstance(t, str) else tuple(f(x) for x in t)
    for g in ("W5", "U3", "E1"):
        S = json.load(open(next(x for x in files if x.endswith(f"learn_{g}.json")))); Ev = {(e["arm"], e["n"]): e["rows"] for e in json.load(open(next(x for x in files if x.endswith(f"eval_{g}.json"))))}
        for arm in ("ABS", "STITCH"):
            lang = L.Lang([{"arity": c["arity"], "body": f(c["body"])} for c in S[arm]["snapshots"]["80"]["concepts"]])
            for o, y in zip(fit[g]["eval"][:40], Ev[arm, 80]):
                B.MEMO.clear(); r, _ = B.attempt(o, lang, 1.0); n += 1; bad += (r["id"], r["s"], r["p"], r["a"]) != (y["id"], y["s"], y["p"][0], y["a"][0])
    say("wide tool equals the judged records (structure, prediction, work)", bad == 0, f"{n} problems, {bad} different"); ok &= bad == 0
    print("ALL PASS" if ok else "SOMETHING FAILED"); return ok


if __name__ == "__main__":
    sys.exit(0 if main(*sys.argv[1:2]) else 1)
