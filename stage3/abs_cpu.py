"""Real CPU time of the languages (ABS study): the engine is plain Python as nsub is; budgets are process CPU seconds.
RESET runs nsub.search.enum_first itself, untouched. A learned language runs the same loop with the longer lists; a concept is
compiled to one Python function over the whole vector.
  python3 abs_cpu.py check <prefix> <group>                    the loop below = the C program (terms, applications)
  python3 abs_cpu.py run <prefix> <budget seconds> <per group> <groups,comma>   one worker, arms interleaved problem by problem"""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "results/L3/abs")
import abs_enum as E, abs_lang as L, abs_run as R
from nsub import search as Q
from nsub.sem import _U, _B, BOUND, NONINCREASING


def compiled(body, arity):
    """body as Python source: every inner value is checked as nsub checks it"""
    code, n = [], [0]

    def go(t):
        if isinstance(t, str): return {"#0": "h0", "#1": "h1"}.get(t, t)
        a = [go(c) for c in t[1:]]; n[0] += 1; v = f"t{n[0]}"; o = t[0]
        if o in ("div", "mod"): code.append(f"if not {a[1]}: return None")
        code.append(v + " = " + {"inc": "{0} + 1", "dec": "{0} - 1 if {0} else 0", "dbl": "2 * {0}", "half": "{0} // 2", "sq": "{0} * {0}", "add": "{0} + {1}", "sub": "{0} - {1} if {0} > {1} else 0", "mul": "{0} * {1}",
                                "div": "{0} // {1}", "mod": "{0} % {1}", "max": "{0} if {0} > {1} else {1}", "min": "{0} if {0} < {1} else {1}"}[o].format(*a))
        if o not in NONINCREASING: code.append(f"if {v} > BOUND: return None")
        return v
    r = go(body); H = ["h0", "h1"][:arity]; lv = [l for l in L.LEAVES if l in L.leaves(body)]
    src = f"def f({', '.join(['V0', 'V1'][:arity] + ['L_' + l for l in lv])}):\n    out = []\n    for {', '.join(H + lv)}, in zip({', '.join(['V0', 'V1'][:arity] + ['L_' + l for l in lv])}):\n" + "".join(f"        {c}\n" for c in code) + f"        out.append({r})\n    return tuple(out)\n"
    env = {"BOUND": BOUND}; exec(src, env); return env["f"], lv


def loop(leaves, ys, ctx, t_end, max_ops=None, need=(), tag="main", depth=0):
    """nsub.search._fresh (skip_bound) with the concepts of ctx.lang behind the base operations"""
    lang = ctx.lang
    if not lang.c: return Q.enum_first(leaves, ys, ctx, t_end, max_ops, need, tag, depth)
    if not hasattr(lang, "_py"): lang._py = {c["name"]: compiled(c["body"], c["arity"]) for c in lang.c if c["arity"]}
    env = E.with_leaves(lang, leaves, ctx); m = len(ys); now, sem, ap = ctx.now, ctx.sem, ctx.apps; wu = ctx.mode == "wu"
    U, B = list(sem.U.items()), list(sem.B.items()); own = lambda lv: [leaves[l] for l in lv]
    CU = [(c["name"], lang._py[c["name"]][0], own(lang._py[c["name"]][1]), L.ops(c["body"]) * m) for c in lang.c if c["arity"] == 1]
    CB = [(c["name"], lang._py[c["name"]][0], own(lang._py[c["name"]][1]), L.ops(c["body"]) * m) for c in lang.c if c["arity"] == 2]
    seen, lv = {}, {0: []}
    for name, v in env.items():
        if v not in seen: seen[v] = name; lv[0].append(v)
    if ys in seen: return seen[ys]
    s = 0
    while max_ops is None or s < max_ops:
        s += 1; cur = {}
        for v in lv[s - 1]:
            if now() > t_end: return None
            t = seen[v]
            for name, op in U:
                w = tuple(op(a) for a in v)
                if ((None in w) if name in NONINCREASING else max(w) > BOUND) or w in seen or w in cur: continue
                cur[w] = (name, t)
                if w == ys: return cur[w]
            for name, f, a, c in CU:
                w = f(v, *a)
                if wu: ap[0] += c
                if w is None or w in seen or w in cur: continue
                cur[w] = (name, t)
                if w == ys: return cur[w]
        for a in range(0, s):
            for v1 in lv[a]:
                if now() > t_end: return None
                t1 = seen[v1]
                for v2 in lv[s - 1 - a]:
                    t2 = seen[v2]
                    for name, op in B:
                        w = tuple(op(p, q) for p, q in zip(v1, v2))
                        if ((None in w) if name in NONINCREASING else max(w) > BOUND) or w in seen or w in cur: continue
                        cur[w] = (name, t1, t2)
                        if w == ys: return cur[w]
                    for name, f, x, c in CB:
                        w = f(v1, v2, *x)
                        if wu: ap[0] += c
                        if w is None or w in seen or w in cur: continue
                        cur[w] = (name, t1, t2)
                        if w == ys: return cur[w]
        if not cur: return None
        seen.update(cur); lv[s] = list(cur)
    return None


def language(S, arm, n):
    return L.Lang([R.tup(c) for c in S[arm]["snapshots"][str(n)]["concepts"]])


def check(prefix, group):
    P = R.data(prefix, group)["eval"]; S = json.load(open(os.path.join(OUT, f"{prefix}runs/learn_{group}.json"))); ok = n = 0
    for arm, k in (("RESET", 80), ("ABS", 20), ("ABS", 80), ("STITCH", 80)):
        l = language(S, arm, k)
        for o in P[::7]:
            E.MEMO.clear(); a, _ = E.attempt(o, l, 0.05); r = [a] + [E.attempt(o, l, 0.05, enum=e)[0] for e in (loop, E.plain)]
            n += 2; ok += (r[1] == r[0]) + (r[2] == r[0])
    print(json.dumps({"group": group, "Python loop and plain version = C program (whole problems)": [ok, n]})); assert ok == n


def run(prefix, budget, per, groups):
    out = []; import gc
    for g in groups:
        S = json.load(open(os.path.join(OUT, f"{prefix}runs/learn_{g}.json"))); P = R.data(prefix, g)["eval"][:per]
        A = [("RESET", E.EMPTY), ("ABS", language(S, "ABS", 80)), ("STITCH", language(S, "STITCH", 80)), ("ABS10", language(S, "ABS", 10))]
        for i, o in enumerate(P):
            for arm, l in A[i % len(A):] + A[:i % len(A)]:
                gc.collect(); r, _ = E.attempt(o, l, budget / 20.0, mode="cpu", enum=loop); out.append({"group": g, "arm": arm, "id": o["id"], "p": r["p"], "cpu": round(r["cpu"], 4)})
        print(g, time.strftime("%H:%M:%S"), {a: [sum(x["cpu"] for x in out if x["group"] == g and x["arm"] == a)] for a, _ in A}, flush=True)
    json.dump({"budget": budget, "rows": out}, open(os.path.join(OUT, f"{prefix}cpu_{budget:g}s.json"), "w"))


if __name__ == "__main__":
    pre = sys.argv[2].replace("-", "")
    check(pre, sys.argv[3]) if sys.argv[1] == "check" else run(pre, float(sys.argv[3]), int(sys.argv[4]), sys.argv[5].split(","))
