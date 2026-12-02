"""Forward behaviour-dedup enumeration + goal regression (inverse reasoning from operation semantics).
Goals: target and its unary preimages (invertible Map lambdas, Reverse, Scanl1 (+)/(-)).  When a value v exists,
ZipWith (+)/(-)/(*) partners required for each goal are computed and looked up in the bank."""
import sys, json, time, itertools
sys.path.insert(0, ".")
import deepcoder_synth as S
from deepcoder_synth import D, ok, frz, typ, apply_all, candidates, SIGS, parse_inputs, to_program, check

INV_MAP = {"(+1)": lambda y: y - 1, "(-1)": lambda y: y + 1, "(*(-1))": lambda y: -y,
           "(*2)": lambda y: y // 2 if y % 2 == 0 else None, "(*3)": lambda y: y // 3 if y % 3 == 0 else None,
           "(*4)": lambda y: y // 4 if y % 4 == 0 else None}

def lst_map(f, vals):
    out = []
    for v in vals:
        if type(v) != list: return None
        r = [f(x) for x in v]
        if any(x is None for x in r) or not ok(r): return None
        out.append(r)
    return tuple(out)

def unary_preimages(vals):
    """yield (wrap(expr)->expr, preimage values)"""
    for lam, f in INV_MAP.items():
        p = lst_map(f, vals)
        if p is not None: yield ((lambda lam: lambda e: ("app", ("Map", lam), (e,)))(lam), p)
    if all(type(v) == list for v in vals):
        yield (lambda e: ("app", ("Reverse",), (e,)), tuple(list(reversed(v)) for v in vals))
        d = []
        for v in vals:                                   # Scanl1 (+) inverse: differences
            d.append([v[0]] + [v[i] - v[i-1] for i in range(1, len(v))] if v else [])
        if all(ok(x) for x in d): yield (lambda e: ("app", ("Scanl1", "(+)"), (e,)), tuple(d))
        d = []
        for v in vals:                                   # Scanl1 (-): y_i = y_{i-1} - x_i
            d.append([v[0]] + [v[i-1] - v[i] for i in range(1, len(v))] if v else [])
        if all(ok(x) for x in d): yield (lambda e: ("app", ("Scanl1", "(-)"), (e,)), tuple(d))

ZIP_INV = {  # goal g, known a -> needed b for ZipWith(op)(a, b) == g  (and a as second arg)
    "(+)": [(lambda g, a: g - a, False)],
    "(-)": [(lambda g, a: a - g, False), (lambda g, a: a + g, True)],    # a-b=g -> b=a-g ; b-a=g with a second
    "(*)": [(lambda g, a: (g // a) if a != 0 and g % a == 0 else (None if a != 0 or g != 0 else "any"), False)],
}

PRIOR = None  # token -> cost (-log p); None = uniform


def pcost(expr):
    if expr[0] != "app" or not PRIOR:
        return 0.0
    t = " ".join(expr[1])
    return PRIOR.get(t, PRIOR.get("<unk>", 5.0)) + sum(pcost(a) for a in expr[2])


def synthesize(inputs, outputs, max_stmts=5, time_limit=20.0, depth_goals=2):
    envs = [parse_inputs(s) for s in inputs]
    target_raw = tuple(D.str_to_result(o) for o in outputs)
    names = list(envs[0].keys())
    bank, vals, by_cost = {}, {}, {0: []}
    # goals: frozen behaviour -> (cost of wrapper, builder expr->expr, raw)
    goals = {frz(target_raw): (0, lambda e: e, target_raw)}
    frontier = list(goals.items())
    for _ in range(depth_goals):
        nxt = []
        for g, (cw, wrap, raw) in frontier:
            for w2, pre in unary_preimages(raw):
                k = frz(pre)
                if k not in goals:
                    goals[k] = (cw + 1, (lambda wrap, w2: lambda e: wrap(w2(e)))(wrap, w2), pre); nxt.append((k, goals[k]))
        frontier = nxt
    list_goals = [(g, v) for g, v in goals.items() if all(type(x) == list for x in v[2])]
    t0 = time.process_time()

    best = [None]                                       # (total statements, expr): Occam order, not discovery order

    def offer(cost, expr):
        key = (cost, pcost(expr))
        if best[0] is None or key < best[0][0]:
            best[0] = (key, expr)

    def found(r):
        if r in goals:
            cw, wrap, _ = goals[r]; offer(bank[r][0] + cw, wrap(bank[r][1]))
        if type(vals[r][0]) != list: return None
        a = vals[r]
        for g, (cw, wrap, graw) in list_goals:
            if any(len(x) != len(y) for x, y in zip(a, graw)): continue
            for lam, invs in ZIP_INV.items():
                for inv, a_second in invs:
                    need = []
                    for x, y in zip(a, graw):
                        col = [inv(gi, ai) for gi, ai in zip(y, x)]
                        if any(c is None or c == "any" for c in col): need = None; break
                        need.append(col)
                    if need is None or not all(ok(c) for c in need): continue
                    k = frz(need)
                    if k in bank:
                        args = (bank[k][1], bank[r][1]) if a_second else (bank[r][1], bank[k][1])
                        offer(bank[k][0] + bank[r][0] + 1 + cw, wrap(("app", ("ZipWith", lam), args)))
        return None

    def add(r, raw, c, expr):
        bank[r] = (c, expr); vals[r] = raw; by_cost[c].append(r)
        return found(r)

    for n in names:
        raw = tuple(e[n] for e in envs); b = frz(raw)
        if b not in bank:
            add(b, raw, 0, ("var", n))
    for c in range(1, max_stmts + 1):
        if best[0] is not None and best[0][0][0] <= c - 1:   # all equal-length alternatives collected
            return best[0][1]
        by_cost[c] = []
        for op, sig in SIGS.items():
            for toks, fn in candidates(op, None, sig):
                k = len(sig)
                for costs in itertools.product(range(c), repeat=k):
                    if sum(costs) != c - 1: continue
                    pools = [[b for b in by_cost[cc] if typ(vals[b]) == ty] for ty, cc in zip(sig, costs)]
                    for args in itertools.product(*pools):
                        raw = apply_all(fn, [vals[a] for a in args])
                        if raw is None: continue
                        r = frz(raw)
                        ex = ("app", toks, tuple(bank[a][1] for a in args))
                        if r in bank:
                            if PRIOR and bank[r][0] == c and pcost(ex) < pcost(bank[r][1]):
                                bank[r] = (c, ex); found(r)
                            continue
                        add(r, raw, c, ex)
                if time.process_time() - t0 > time_limit:
                    return best[0][1] if best[0] else None
    return best[0][1] if best[0] else None

if __name__ == "__main__":
    split, stride, budget = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
    tag = sys.argv[4] if len(sys.argv) > 4 else "occam"
    if len(sys.argv) > 5:
        PRIOR = json.load(open(sys.argv[5]))
    rows = [json.loads(l) for l in open(f"/home/claude/ext/exedec/data/test_data/deepcoder/{split}.jsonl")][::stride]
    solved, cpu, out = 0, 0.0, []
    for d in rows:
        t = time.process_time(); expr = synthesize(d["inputs"], d["outputs"], time_limit=budget); dt = time.process_time() - t
        cpu += dt; okk = False; prog = None
        if expr is not None:
            prog = to_program(expr, list(parse_inputs(d["inputs"][0]).keys()))
            try: okk = check(prog, d["inputs"], d["outputs"])
            except Exception: okk = False  # exceeds DSL limit of 10 variables
        solved += okk
        out.append({"index": d["index"], "solved": okk, "program": prog, "gold": d["program"], "cpu": round(dt, 3)})
    print(json.dumps({"split": split, "bidir": True, "n": len(rows), "solved": solved, "cpu_mean": round(cpu / len(rows), 3)}), flush=True)
    json.dump(out, open(f"{tag}_{split}_{len(rows)}.json", "w"))
