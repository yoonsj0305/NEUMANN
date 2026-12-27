"""AR55 (contract results/L3/L3_AR55_CONTRACT.md): falsification tests F1-F3 of the decomposition hypothesis
(stage3/ESSENCE.md). One enumerator for every arm: bottom-up enumeration with observational equivalence over named
leaves (quantities) and the domain's base operations; arms differ only in which quantities are leaves and in the size
bound. No new solving mechanism; nothing here is used by the engine.

F1  external recurrences (F55R): STD (leaf n), STDSELF (leaves n, a(n-1), a(n-2), a(n-3); any size),
    D55 (n plus one subset of the lags at a time, k = 1, 2, 3; relation of <= 3 operations).
F2  library scaling (S19 depth 2-4, library = the previous law + distractors to L in {10, 40, 160}):
    C1 (each law alone as a quantity, relation <= 3 operations) vs OPS (all laws as unary operations, any size).
F3  information condition (S19 depth 2-5): library = {previous law} / {lg of the previous law} / {} with C1 then
    enumeration over n.
Usage: python3 l3f55.py F1|F2|F3 <outdir>"""
import itertools, json, math, os, random, sys, time
import loop2, loop3
import l3s5_axiom as X

CPU = 20.0
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results/L3/ar55")


def _big(v):
    return v is None or loop2.DOM["big"](v)


def enum_first(leaves, ys, t_end, max_ops=None, need=()):
    """smallest term (by operations) over the leaves whose vector equals ys; one term per vector; None if none
    within max_ops or the CPU deadline. need: leaf names the term must contain."""
    U, B = list(loop2.UNARY.items()), list(loop2.BINARY.items())
    seen, lv = {}, {0: []}
    ok = lambda t: all(f"'{n}'" in repr(t) or t == n for n in need)
    for name, v in leaves.items():
        if v not in seen:
            seen[v] = name; lv[0].append(v)
    if ys in seen and ok(seen[ys]):
        return seen[ys]
    s = 0
    while max_ops is None or s < max_ops:
        s += 1
        cur = {}
        for v in lv[s - 1]:
            if time.process_time() > t_end:
                return None
            t = seen[v]
            for name, op in U:
                try:
                    w = tuple(op(a) for a in v)
                except Exception:
                    continue
                if any(_big(b) for b in w) or w in seen or w in cur:
                    continue
                cur[w] = (name, t)
                if w == ys and ok(cur[w]):
                    return cur[w]
        for a in range(0, s):
            for v1 in lv[a]:
                if time.process_time() > t_end:
                    return None
                t1 = seen[v1]
                for v2 in lv[s - 1 - a]:
                    t2 = seen[v2]
                    for name, op in B:
                        try:
                            w = tuple(op(p, q) for p, q in zip(v1, v2))
                        except Exception:
                            continue
                        if any(_big(b) for b in w) or w in seen or w in cur:
                            continue
                        cur[w] = (name, t1, t2)
                        if w == ys and ok(cur[w]):
                            return cur[w]
        if not cur:
            return None
        seen.update(cur); lv[s] = list(cur)
    return None


def ev(t, env):
    if isinstance(t, str):
        return env[t]
    a = ev(t[1], env)
    if a is None:
        return None
    try:
        if len(t) == 2:
            v = loop2.UNARY[t[0]](a)
        else:
            b = ev(t[2], env)
            v = None if b is None else loop2.BINARY[t[0]](a, b)
    except Exception:
        return None
    return None if _big(v) else v


def ops(t):
    return 0 if isinstance(t, str) else 1 + sum(ops(c) for c in t[1:])


# ---------------------------------------------------------------- F1
def f1_tasks():
    return json.load(open(os.path.join(OUT, os.environ.get("F55_F1", "f55r_tasks.json"))))["tasks"]


def f1_predict(t, off, fit, lags, upto):
    """unfold the relation over the lags from the fit (all fit terms are observed bases)"""
    memo = dict(fit)
    for n in range(off + len(fit), upto + 1):
        env = {"x": n}
        for k in lags:
            env[f"r{k}"] = memo.get(n - k)
        v = ev(t, env)
        if v is None:
            return memo
        memo[n] = v
    return memo


def f1_run(arm):
    rows = []
    for o in f1_tasks():
        loop3.set_dom("nat")
        off, terms = o["offset"], o["terms"]
        fit = {off + i: terms[i] for i in range(16)}
        hid = {off + i: terms[i] for i in range(16, 30)}
        t0 = time.process_time(); end = t0 + CPU
        term, lags = None, ()
        if arm == "STD":
            xs = sorted(fit)
            term = enum_first({"x": tuple(xs)}, tuple(fit[n] for n in xs), end)
        else:
            xs = [n for n in sorted(fit) if n - 3 in fit]
            ys = tuple(fit[n] for n in xs)
            leaf = lambda k: tuple(fit[n - k] for n in xs)
            if arm == "STDSELF":
                lags = (1, 2, 3)
                term = enum_first(dict({"x": tuple(xs)}, **{f"r{k}": leaf(k) for k in lags}), ys, end)
            else:                                            # D55: one subset of quantities at a time, bounded relation
                for k in (0, 1, 2, 3):                     # the empty subset first: n alone
                    for sub in itertools.combinations((1, 2, 3), k):
                        term = enum_first(dict({"x": tuple(xs)}, **{f"r{j}": leaf(j) for j in sub}), ys, end, max_ops=3,
                                          need=[f"r{j}" for j in sub])
                        if term is not None:
                            lags = sub; break
                    if term is not None or time.process_time() > end:
                        break
        cpu = time.process_time() - t0
        if term is None:
            v = "UNSOLVED"
        elif arm == "STD":
            v = "VERIFIED" if all(ev(term, {"x": n}) == y for n, y in hid.items()) else "WRONG"
        else:
            memo = f1_predict(term, off, [(n, fit[n]) for n in sorted(fit)], lags, max(hid))
            v = "VERIFIED" if all(memo.get(n) == y for n, y in hid.items()) else "WRONG"
        rows.append({"name": o["id"], "arm": arm, "verdict": v, "cpu": round(cpu, 3), "term": repr(term) if term else None,
                     "ops": ops(term) if term else None, "lags": list(lags)})
        print("F1", arm, o["id"], v, round(cpu, 2), flush=True)
    return rows


# ---------------------------------------------------------------- F2 / F3 (S19 depth lineages)
SET = os.environ.get("F55_SET", "S19")          # development smoke test: F55_SET=S19D


def s19(lo=2, hi=4):
    import l3ar_harness as H, l3ar53_lineages as L53
    ts = L53.tasks(H.T, SET)
    by = {}
    for t in ts:
        by.setdefault(t.meta["lineage"], []).append(t)
    out = []
    for lin, seq in by.items():
        seq.sort(key=lambda t: t.generation)
        for k in range(1, len(seq)):
            if lo <= seq[k].generation <= hi:
                out.append((seq[k], seq[k - 1].function))
    return out


def distractors(n, seed, avoid):
    import l3ar_families as FAM
    r = random.Random(seed)
    pts = list(range(64))
    out, keys = [], {tuple(avoid(x) for x in pts)}
    while len(out) < n:
        t = FAM.rand_term(r, ["u"], r.choice((2, 3, 4)), need="u")
        if t is None:
            continue
        f = (lambda t: lambda x: X.ev_xr(t, x, 0))(t)
        try:
            v = tuple(f(x) for x in pts)
        except Exception:
            continue
        if any(a is None for a in v) or v in keys or len(set(v)) < 4:
            continue
        keys.add(v); out.append(f)
    return out


def c1(task, lib, end):
    fit = [(x, y) for x, y in task._fit() if y is not None]
    xs, ys = tuple(x for x, _ in fit), tuple(y for _, y in fit)
    for i, Z in enumerate(lib):
        try:
            rv = tuple(Z(x) for x in xs)
        except Exception:
            continue
        if any(v is None for v in rv):
            continue
        t = enum_first({"u": xs, "r": rv}, ys, end, max_ops=3, need=["r"])
        if t is not None:
            return (lambda t, Z: lambda x: (lambda r: None if r is None else ev(t, {"u": x, "r": r}))(Z(x)))(t, Z), i
        if time.process_time() > end:
            break
    return None, None


def judge(task, f):
    if f is None:
        return "UNSOLVED"
    seen = {x for x, _ in task._fit()}
    for x in task._hidden(seen):
        try:
            if f(x) != task.function(x):
                return "WRONG"
        except Exception:
            return "WRONG"
    return "VERIFIED"


def f2_run():
    import l3m54 as M
    rows = []
    for task, prev in s19():
        loop3.set_dom("nat")
        pool = distractors(159, "AR55-F2-" + task.name, prev)
        for L in (10, 40, 160):
            r = random.Random("AR55-F2-pos-" + task.name + str(L))
            lib = pool[:L - 1]; lib.insert(r.randrange(L), prev)
            for arm in ("C1", "OPS"):
                t0 = time.process_time(); end = t0 + CPU
                if arm == "C1":
                    f, _ = c1(task, lib, end)
                else:
                    ex = [(x, y) for x, y in task._fit() if y is not None]
                    M.T0 = t0
                    cands = M.candidates(ex, lib, end)
                    f = (lambda t: lambda x: M.ev(t, dict({"x": x}, **{f"z{i}": Z(x) for i, Z in enumerate(lib)}), lib))(cands[0]) if cands else None
                cpu = time.process_time() - t0
                rows.append({"name": task.name, "L": L, "arm": arm, "verdict": judge(task, f), "cpu": round(cpu, 3)})
                print("F2", task.name, L, arm, rows[-1]["verdict"], round(cpu, 2), flush=True)
    return rows


def f3_run():
    rows = []
    for task, prev in s19(2, 5):
        loop3.set_dom("nat")
        low = (lambda p: lambda x: (lambda v: None if v is None else v.bit_length())(p(x)))(prev)   # many-to-one
        for cond, lib in (("informative", [prev]), ("uninformative", [low]), ("none", [])):
            t0 = time.process_time(); end = t0 + CPU
            f, _ = c1(task, lib, end) if lib else (None, None)
            if f is None and time.process_time() < end:
                fit = [(x, y) for x, y in task._fit() if y is not None]
                t = enum_first({"x": tuple(x for x, _ in fit)}, tuple(y for _, y in fit), end)
                f = (lambda t: lambda x: ev(t, {"x": x}))(t) if t is not None else None
            cpu = time.process_time() - t0
            rows.append({"name": task.name, "cond": cond, "verdict": judge(task, f), "cpu": round(cpu, 3)})
            print("F3", task.name, cond, rows[-1]["verdict"], round(cpu, 2), flush=True)
    return rows


def build_f55r(seqroot, out):
    """F1 task set from OEIS metadata only: A002000-A006999, a constant-coefficient linear recurrence of order <= 3
    stated in %F or %N, keywords nonn (not fini/dead/dumb/word/cons), >= 30 terms from the offset, all <= 1e15"""
    import glob, re
    pat = re.compile(r"a\(n\)\s*=\s*((?:[+-]?\s*(?:\d+\s*\*\s*)?a\(n\s*-\s*[123]\)\s*)+)(?:([+-]\s*\d+))?\s*(?:[.;,]|for|with|$)")
    rows = []
    for blk in os.environ.get("F55_BLOCKS", "A002,A003,A004,A005,A006").split(","):
        for path in sorted(glob.glob(os.path.join(seqroot, blk, "A*.seq"))):
            txt = open(path).read()
            hit = next((m.group(0) for l in re.findall(r"^%[FN] \S+ (.*)$", txt, re.M) if (m := pat.search(l))), None)
            if not hit:
                continue
            kw = set((re.findall(r"^%K \S+ (.*)$", txt, re.M) or [""])[0].split(","))
            if "nonn" not in kw or kw & {"fini", "dead", "dumb", "word", "cons"}:
                continue
            try:
                vals = [int(v) for v in "".join(re.findall(r"^%[STU] \S+ (.*)$", txt, re.M)).replace(" ", "").strip(",").split(",") if v]
                off = int(re.findall(r"^%O \S+ (-?\d+)", txt, re.M)[0])
            except Exception:
                continue
            if len(vals) < 30 or off < 0 or max(vals[:30]) > 10 ** 15:
                continue
            nm = (re.findall(r"^%N \S+ (.*)$", txt, re.M) or [""])[0]
            rows.append({"id": os.path.basename(path)[:-4], "offset": off, "terms": vals[:30], "stated": hit[:80], "name": nm[:120]})
    os.makedirs(out, exist_ok=True)
    json.dump({"source": "https://github.com/oeis/oeisdata seq/" + os.environ.get("F55_BLOCKS", "A002..A006"), "tasks": rows},
              open(os.path.join(out, os.environ.get("F55_F1", "f55r_tasks.json")), "w"), indent=1)
    print("F55R", len(rows))


if __name__ == "__main__" and sys.argv[1] == "build":
    build_f55r(sys.argv[2], OUT); sys.exit(0)

if __name__ == "__main__":
    which, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    loop3.set_dom("nat"); X.STREAMS = X.LISTS = None
    if which == "F1":
        rows = [r for a in ("STD", "STDSELF", "D55") for r in f1_run(a)]
    elif which == "F2":
        rows = f2_run()
    else:
        rows = f3_run()
    json.dump(rows, open(os.path.join(out, f"{which}.json"), "w"), indent=1)
