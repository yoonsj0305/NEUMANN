"""Compiled behaviour-dedup enumerator for the ExeDec DeepCoder DSL + batched inverse join + Occam choice.

Value = int64 row of NEX*6 slots: per example [len (-1 = int), v0..v4] (padding 0).  Dedup by 64-bit row hash in a
numba dict.  Semantics mirror deepcoder_dsl exactly (checked op by op in selftest()).
"""
import sys
import json
import time
import numpy as np
import numba as nb
from numba import types
from numba.typed import Dict

sys.path.insert(0, "/home/claude/ext/nsynth")
from deepcoder_synth import D, parse_inputs, to_program, check   # noqa: E402

NEX, W = 3, 6
ROW = NEX * W
MAXV = 50
LAM1 = ["(+1)", "(-1)", "(*2)", "(/2)", "(*(-1))", "(**2)", "(*3)", "(/3)", "(*4)", "(/4)"]
LAMB = ["(>0)", "(<0)", "(%2==0)", "(%2==1)"]
LAM2 = ["(+)", "(-)", "(*)", "(min)", "(max)"]
# op table: (name, lambda token or None, arg types ('L' list, 'I' int), out type)
OPS = [("Head", None, "L", "I"), ("Last", None, "L", "I"), ("Minimum", None, "L", "I"), ("Maximum", None, "L", "I"),
       ("Sum", None, "L", "I")]
OPS += [("Count", l, "L", "I") for l in LAMB]
OPS += [("Reverse", None, "L", "L"), ("Sort", None, "L", "L")]
OPS += [("Map", l, "L", "L") for l in LAM1]
OPS += [("Filter", l, "L", "L") for l in LAMB]
OPS += [("Scanl1", l, "L", "L") for l in LAM2]
OPS += [("Take", None, "IL", "L"), ("Drop", None, "IL", "L"), ("Access", None, "IL", "I")]
OPS += [("ZipWith", l, "LL", "L") for l in LAM2]
N_OPS = len(OPS)
NBASE = N_OPS
MSTEP = np.zeros((1, 4, 3), dtype=np.int64)
MLEN = np.zeros(1, dtype=np.int64)
MACROS = []          # (sig, out, steps[(op, r1, r2)])


def load_macros(macros):
    """macros: list of {"sig":..,"out":..,"steps":[[op,r1,r2],...]} (refs: -1 first param, -2 second, k step k)"""
    global MSTEP, MLEN, MACROS
    del OPS[NBASE:]
    MACROS = [(m["sig"], m["out"], [tuple(x) for x in m["steps"]]) for m in macros]
    MSTEP = np.zeros((max(1, len(MACROS)), 4, 3), dtype=np.int64)
    MLEN = np.zeros(max(1, len(MACROS)), dtype=np.int64)
    for i, (sig, out, steps) in enumerate(MACROS):
        MLEN[i] = len(steps)
        for j, st in enumerate(steps):
            MSTEP[i, j] = st
        OPS.append(("MACRO", i, sig, out))
HWEIGHTS_ALL = np.random.default_rng(7).integers(1, 2 ** 62, size=6 * 12, dtype=np.int64)
HWEIGHTS = HWEIGHTS_ALL[:ROW]


@nb.njit(cache=True)
def lam1(k, x):
    if k == 0: return x + 1
    if k == 1: return x - 1
    if k == 2: return x * 2
    if k == 3: return x // 2
    if k == 4: return -x
    if k == 5: return x * x
    if k == 6: return x * 3
    if k == 7: return x // 3
    if k == 8: return x * 4
    return x // 4


@nb.njit(cache=True)
def lamb(k, x):
    if k == 0: return x > 0
    if k == 1: return x < 0
    if k == 2: return x % 2 == 0
    return x % 2 == 1


@nb.njit(cache=True)
def lam2(k, x, y):
    if k == 0: return x + y
    if k == 1: return x - y
    if k == 2: return x * y
    if k == 3: return min(x, y)
    return max(x, y)


@nb.njit(cache=True)
def apply_ex(op, a, b, out, base):
    """apply op to example slice a (and b) writing into out[base:base+6]; return False if invalid"""
    la = a[0]
    out[base] = 0
    for s in range(1, 6):
        out[base + s] = 0
    if op <= 4:                                   # list -> int
        if la < 0: return False
        if op <= 3 and la == 0: return False
        if op == 0: v = a[1]
        elif op == 1: v = a[la]
        elif op == 2:
            v = a[1]
            for i in range(2, la + 1): v = min(v, a[i])
        elif op == 3:
            v = a[1]
            for i in range(2, la + 1): v = max(v, a[i])
        else:
            v = 0
            for i in range(1, la + 1): v += a[i]
        out[base] = -1; out[base + 1] = v
        return -MAXV <= v <= MAXV
    if op <= 8:                                   # Count
        if la < 0: return False
        c = 0
        for i in range(1, la + 1):
            if lamb(op - 5, a[i]): c += 1
        out[base] = -1; out[base + 1] = c
        return True
    if op <= 10:                                  # Reverse, Sort
        if la < 0: return False
        out[base] = la
        if op == 9:
            for i in range(la): out[base + 1 + i] = a[la - i]
        else:
            tmp = np.sort(a[1:la + 1])
            for i in range(la): out[base + 1 + i] = tmp[i]
        return True
    if op <= 20:                                  # Map
        if la < 0: return False
        out[base] = la
        for i in range(la):
            v = lam1(op - 11, a[1 + i])
            if v < -MAXV or v > MAXV: return False
            out[base + 1 + i] = v
        return True
    if op <= 24:                                  # Filter
        if la < 0: return False
        n = 0
        for i in range(la):
            if lamb(op - 21, a[1 + i]):
                out[base + 1 + n] = a[1 + i]; n += 1
        out[base] = n
        return True
    if op <= 29:                                  # Scanl1
        if la < 0: return False
        out[base] = la
        if la == 0: return True
        acc = a[1]; out[base + 1] = acc
        ok = -MAXV <= acc <= MAXV
        for i in range(1, la):
            acc = lam2(op - 25, acc, a[1 + i])
            if acc < -MAXV or acc > MAXV: ok = False
            out[base + 1 + i] = acc
        return ok
    if op <= 32:                                  # Take, Drop, Access: a = int, b = list
        if la != -1 or b[0] < 0: return False
        n = a[1]; lb = b[0]
        if op == 32:
            if n < 0 or n >= lb: return False
            out[base] = -1; out[base + 1] = b[1 + n]
            return True
        # python slicing xs[:n] / xs[n:]
        if n < 0:
            k = lb + n
            if k < 0: k = 0
        else:
            k = n if n < lb else lb
        if op == 30:
            out[base] = k
            for i in range(k): out[base + 1 + i] = b[1 + i]
        else:
            out[base] = lb - k
            for i in range(k, lb): out[base + 1 + i - k] = b[1 + i]
        return True
    # ZipWith
    if la < 0 or b[0] < 0: return False
    n = min(la, b[0])
    out[base] = n
    for i in range(n):
        v = lam2(op - 33, a[1 + i], b[1 + i])
        if v < -MAXV or v > MAXV: return False
        out[base + 1 + i] = v
    return True


@nb.njit(cache=True)
def apply_any(op, a, b, out, base, MSTEP, MLEN, NBASE, tmp):
    if op < NBASE:
        return apply_ex(op, a, b, out, base)
    m = op - NBASE
    for s in range(MLEN[m]):
        sop = MSTEP[m, s, 0]
        r1 = MSTEP[m, s, 1]; r2 = MSTEP[m, s, 2]
        x = a if r1 == -1 else (b if r1 == -2 else tmp[r1])
        y = a if r2 == -1 else (b if r2 == -2 else tmp[r2])
        if not apply_ex(sop, x, y, tmp[s], 0):
            return False
    last = MLEN[m] - 1
    for t in range(6):
        out[base + t] = tmp[last, t]
    return True


@nb.njit(cache=True)
def run_batch(op, IA, IB, V, seen, hw, out_rows, out_a, out_b, cap, MSTEP, MLEN, NBASE):
    """apply op over all (i in IA) x (j in IB) (IB empty = unary); keep results with unseen hash"""
    k = 0
    row = np.zeros(V.shape[1], dtype=np.int64)
    tmp = np.zeros((4, 6), dtype=np.int64)
    unary = IB.shape[0] == 0
    nb_ = 1 if unary else IB.shape[0]
    NE = V.shape[1] // 6
    for ii in range(IA.shape[0]):
        i = IA[ii]
        for jj in range(nb_):
            j = -1 if unary else IB[jj]
            ok = True
            for e in range(NE):
                base = e * 6
                if unary:
                    r = apply_any(op, V[i, base:base + 6], V[i, base:base + 6], row, base, MSTEP, MLEN, NBASE, tmp)
                else:
                    r = apply_any(op, V[i, base:base + 6], V[j, base:base + 6], row, base, MSTEP, MLEN, NBASE, tmp)
                if not r:
                    ok = False
                    break
            if not ok:
                continue
            h = 0
            for s in range(row.shape[0]):
                h += row[s] * hw[s]
            if h in seen:
                continue
            seen[h] = 1
            out_rows[k] = row
            out_a[k] = i
            out_b[k] = j
            k += 1
            if k >= cap:
                return k, ii
    return k, IA.shape[0]


@nb.njit(cache=True)
def lookup(H, index):
    out = np.full(H.shape[0], -1, dtype=np.int64)
    for t in range(H.shape[0]):
        if H[t] in index:
            out[t] = index[H[t]]
    return out


@nb.njit(cache=True)
def _index_insert(H, index, start):
    for t in range(H.shape[0]):
        index[H[t]] = start + t


@nb.njit(cache=True)
def join_kernel(lo, hi, V, cost, g, hw, index, cw):
    """best ZipWith (+,-,-rev,*) partner for goal g over values lo..hi-1; returns (total, a, b, lam, a_second)"""
    best_t, best_a, best_b, best_l, best_s = 1 << 30, -1, -1, -1, 0
    ROWN = V.shape[1]
    for i in range(lo, hi):
        same = True
        for e in range(g.shape[0] // 6):
            if V[i, e * 6] != g[e * 6] or g[e * 6] < 0:
                same = False
                break
        if not same:
            continue
        for lam in range(4):
            h = 0
            ok = True
            for e in range(g.shape[0] // 6):
                base = e * 6
                n = g[base]
                h += n * hw[base]
                for s in range(1, 6):
                    if s <= n:
                        a = V[i, base + s]; gv = g[base + s]
                        if lam == 0: v = gv - a
                        elif lam == 1: v = a - gv
                        elif lam == 2: v = a + gv
                        else:
                            if a == 0 or gv % a != 0:
                                ok = False
                                break
                            v = gv // a
                        if v < -50 or v > 50:
                            ok = False
                            break
                        h += v * hw[base + s]
                if not ok:
                    break
            if not ok or h not in index:
                continue
            j = index[h]
            t = cost[i] + cost[j] + 1 + cw
            if t < best_t:
                best_t, best_a, best_b, best_l, best_s = t, i, j, lam, (1 if lam == 2 else 0)
    return best_t, best_a, best_b, best_l, best_s


@nb.njit(cache=True)
def join_all(lo, hi, V, cost, g, hw, index, cw, bound, out, cap):
    """every ZipWith partner hit with total cost <= bound: rows (total, a, b, lam)"""
    k = 0
    for i in range(lo, hi):
        same = True
        for e in range(g.shape[0] // 6):
            if V[i, e * 6] != g[e * 6] or g[e * 6] < 0:
                same = False
                break
        if not same:
            continue
        for lam in range(4):
            h = 0
            ok = True
            for e in range(g.shape[0] // 6):
                base = e * 6
                n = g[base]
                h += n * hw[base]
                for s in range(1, 6):
                    if s <= n:
                        a = V[i, base + s]; gv = g[base + s]
                        if lam == 0: v = gv - a
                        elif lam == 1: v = a - gv
                        elif lam == 2: v = a + gv
                        else:
                            if a == 0 or gv % a != 0:
                                ok = False
                                break
                            v = gv // a
                        if v < -50 or v > 50:
                            ok = False
                            break
                        h += v * hw[base + s]
                if not ok:
                    break
            if not ok or h not in index:
                continue
            j = index[h]
            t = cost[i] + cost[j] + 1 + cw
            if t <= bound and k < cap:
                out[k, 0] = t; out[k, 1] = i; out[k, 2] = j; out[k, 3] = lam
                k += 1
    return k


def encode(vals):
    r = np.zeros(len(vals) * W, dtype=np.int64)
    for e, v in enumerate(vals):
        b = e * W
        if type(v) == list:
            r[b] = len(v)
            r[b + 1:b + 1 + len(v)] = v
        else:
            r[b] = -1; r[b + 1] = v
    return r


def decode(row):
    out = []
    for e in range(len(row) // W):
        b = e * W
        out.append(int(row[b + 1]) if row[b] < 0 else [int(x) for x in row[b + 1:b + 1 + row[b]]])
    return out


_LAST = None


def _LAST_set(B, goals, c):
    global _LAST
    _LAST = (B, goals, c)


class Bank:
    def __init__(self, cap=6_000_000):
        cap = min(cap, 60_000_000 // ROW)
        self.V = np.zeros((cap, ROW), dtype=np.int64)
        self.cost = np.zeros(cap, dtype=np.int64)
        self.op = np.full(cap, -1, dtype=np.int64)
        self.a = np.full(cap, -1, dtype=np.int64)
        self.b = np.full(cap, -1, dtype=np.int64)
        self.name = {}
        self.n = 0
        self.seen = Dict.empty(key_type=types.int64, value_type=types.int64)
        self.index = Dict.empty(key_type=types.int64, value_type=types.int64)

    def add_rows(self, rows, c, op, a, b):
        k = rows.shape[0]
        s = slice(self.n, self.n + k)
        self.V[s] = rows; self.cost[s] = c; self.op[s] = op; self.a[s] = a; self.b[s] = b
        _index_insert(rows @ HWEIGHTS, self.index, self.n)
        self.n += k
        return np.arange(s.start, s.stop)

    def expr(self, i):
        if self.op[i] < 0:
            return ("var", self.name[i])
        if self.op[i] >= NBASE:
            sig, out, steps = MACROS[self.op[i] - NBASE]
            pa = self.expr(self.a[i]); pb = self.expr(self.b[i]) if len(sig) == 2 else pa
            built = []
            for op, r1, r2 in steps:
                x = pa if r1 == -1 else (pb if r1 == -2 else built[r1])
                y = pa if r2 == -1 else (pb if r2 == -2 else built[r2])
                name, lam, ssig, _ = OPS[op]
                toks = (name, lam) if lam else (name,)
                built.append(("app", toks, (x, y)) if len(ssig) == 2 else ("app", toks, (x,)))
            return built[-1]
        name, lam, sig, _ = OPS[self.op[i]]
        toks = (name, lam) if lam else (name,)
        if sig in ("IL", "LL"):
            return ("app", toks, (self.expr(self.a[i]), self.expr(self.b[i])))
        return ("app", toks, (self.expr(self.a[i]),))


def goals_of(target):
    """target and unary preimages (depth 2) via operation inverses: (row, wrapper cost, wrap fn)"""
    import bidir
    out = [(target, 0, lambda e: e)]
    frontier = [(target, 0, lambda e: e)]
    for _ in range(2):
        nxt = []
        for g, cw, wrap in frontier:
            if not all(type(x) == list for x in g):
                continue
            for w2, pre in bidir.unary_preimages(tuple(g)):
                item = (list(pre), cw + 1, (lambda wrap, w2: lambda e: wrap(w2(e)))(wrap, w2))
                out.append(item); nxt.append(item)
        frontier = nxt
    seen, res = set(), []
    for g, cw, wrap in out:
        k = repr(g)
        if k not in seen:
            seen.add(k); res.append((encode(g), cw, wrap))
    return res


def set_nex(n):
    global NEX, ROW, HWEIGHTS
    NEX, ROW = n, n * W
    HWEIGHTS = HWEIGHTS_ALL[:ROW]


def synthesize(inputs, outputs, max_stmts=5, time_limit=20.0):
    set_nex(len(inputs))
    envs = [parse_inputs(s) for s in inputs]
    names = list(envs[0].keys())
    target = [D.str_to_result(o) for o in outputs]
    B = Bank()
    for nme in names:
        r = encode([e[nme] for e in envs])
        h = int(r @ HWEIGHTS)
        if h in B.seen:
            continue
        B.seen[h] = 1
        idx = B.add_rows(r[None, :], 0, -1, -1, -1)[0]
        B.name[idx] = nme
    goals = goals_of(target)
    G = np.stack([g for g, _, _ in goals]); GH = G @ HWEIGHTS
    best = [None]

    def offer(cost, e):
        if best[0] is None or cost < best[0][0]:
            best[0] = (cost, e)

    def check_level(lo, hi):
        """direct goal hits + ZipWith partner join for values lo..hi-1"""
        hits = lookup(GH, B.index)
        for gi, k in enumerate(hits):
            if k >= 0:
                offer(B.cost[k] + goals[gi][1], goals[gi][2](B.expr(k)))
        if hi <= lo:
            return
        LAMS = ["(+)", "(-)", "(-)", "(*)"]
        for gi, (g, cw, wrap) in enumerate(goals):
            if np.any(g[0::W] < 0):
                continue
            t, a_i, b_i, lam, a_second = join_kernel(lo, hi, B.V, B.cost, g, HWEIGHTS, B.index, cw)
            if a_i < 0 or (best[0] is not None and t >= best[0][0]):
                continue
            args = (B.expr(b_i), B.expr(a_i)) if a_second else (B.expr(a_i), B.expr(b_i))
            offer(int(t), wrap(("app", ("ZipWith", LAMS[lam]), args)))

    global _LAST
    _LAST = (B, goals, None)

    def _ret():
        if best[0] is None:
            return None
        _LAST_set(B, goals, best[0][0])
        return best[0][1]

    t0 = time.process_time()
    by_cost = {0: np.arange(B.n)}
    check_level(0, B.n)
    cap = 2_000_000
    cap = min(cap, 24_000_000 // ROW)
    rows = np.zeros((cap, ROW), dtype=np.int64); oa = np.zeros(cap, dtype=np.int64); ob = np.zeros(cap, dtype=np.int64)
    for c in range(1, max_stmts + 1):
        if best[0] is not None and best[0][0] <= c - 1:
            return _ret()
        start = B.n
        isl = B.V[:B.n, 0] >= 0
        for op, (name, lam, sig, _) in enumerate(OPS):
            if sig == "L":
                IA = by_cost[c - 1][isl[by_cost[c - 1]]]
                pairs = [(IA, np.zeros(0, dtype=np.int64))]
            else:
                pairs = []
                for c1 in range(c):
                    c2 = c - 1 - c1
                    P1 = by_cost[c1]; P2 = by_cost[c2]
                    IA = P1[~isl[P1]] if sig == "IL" else P1[isl[P1]]
                    IB = P2[isl[P2]]
                    pairs.append((IA, IB))
            for IA, IB in pairs:
                pos = 0
                while pos < IA.shape[0]:
                    k, used = run_batch(op, IA[pos:], IB, B.V, B.seen, HWEIGHTS, rows, oa, ob, cap, MSTEP, MLEN, NBASE)
                    if k:
                        if B.n + k > B.V.shape[0]:
                            return _ret()
                        B.add_rows(rows[:k].copy(), c, op, oa[:k].copy(), ob[:k].copy())
                    pos += max(used, 1) if k >= cap else IA.shape[0] - pos
                    if time.process_time() - t0 > time_limit:
                        check_level(start, B.n)
                        return _ret()
        by_cost[c] = np.arange(start, B.n)
        check_level(start, B.n)
    return _ret()


def selftest(n=3000, seed=0):
    """every op vs the official DSL on random values"""
    rng = np.random.default_rng(seed)
    bad = 0
    for _ in range(n):
        op = int(rng.integers(N_OPS)); name, lam, sig, _ = OPS[op]
        def rl(): return [int(x) for x in rng.integers(-12, 13, size=int(rng.integers(0, 6)))]
        def ri(): return int(rng.integers(-7, 8))
        a = [ri() if sig[0] == "I" else rl() for _ in range(NEX)]
        b = [rl() for _ in range(NEX)] if len(sig) == 2 else a
        ra, rb = encode(a), encode(b)
        row = np.zeros(ROW, dtype=np.int64); ok = True
        for e in range(NEX):
            ok &= apply_ex(op, ra[e * W:e * W + 6], rb[e * W:e * W + 6], row, e * W)
        f = D.TOKEN_TO_OPERATION[name].func
        L = D.TOKEN_TO_LAMBDA[lam].func if lam else None
        want = []
        for e in range(NEX):
            try:
                args = ([L] if L else []) + ([a[e], b[e]] if len(sig) == 2 else [a[e]])
                r = D.TOKEN_TO_OPERATION[name].run(args)
            except Exception:
                r = None
            want.append(r)
        wok = all(r is not None for r in want)
        if wok != bool(ok) or (wok and decode(row) != want):
            bad += 1
            if bad <= 5:
                print("MISMATCH", name, lam, a, b, decode(row) if ok else None, want)
    print("selftest", n, "mismatches", bad)
    return bad


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        sys.exit(1 if selftest() else 0)
    split, stride, budget = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
    tag = sys.argv[4] if len(sys.argv) > 4 else "fast"
    rows_ = [json.loads(l) for l in open(f"/home/claude/ext/exedec/data/test_data/deepcoder/{split}.jsonl")][::stride]
    solved, cpu, out = 0, 0.0, []
    for d in rows_:
        t = time.process_time(); e = synthesize(d["inputs"], d["outputs"], time_limit=budget)
        dt = time.process_time() - t; cpu += dt; okk = False; prog = None
        if e is not None:
            prog = to_program(e, list(parse_inputs(d["inputs"][0]).keys()))
            try:
                okk = check(prog, d["inputs"], d["outputs"])
            except Exception:
                okk = False
        solved += okk
        out.append({"index": d["index"], "solved": okk, "program": prog, "gold": d["program"], "cpu": round(dt, 3)})
    print(json.dumps({"split": split, "n": len(rows_), "solved": solved, "cpu_mean": round(cpu / len(rows_), 3)}), flush=True)
    json.dump(out, open(f"/home/claude/ext/nsynth/{tag}_{split}_{len(rows_)}.json", "w"))


def synthesize_multi(inputs, outputs, max_stmts=5, time_limit=20.0, slack=1, cap=64):
    """run synthesize for the search, then collect all candidates with total cost <= best + slack"""
    global _LAST
    best = synthesize(inputs, outputs, max_stmts=max_stmts, time_limit=time_limit)
    if best is None:
        return []
    Bk, goals, bcost = _LAST
    bound = bcost + slack
    cands = []
    GH = np.stack([g for g, _, _ in goals]) @ HWEIGHTS
    hits = lookup(GH, Bk.index)
    for gi, k in enumerate(hits):
        if k >= 0 and Bk.cost[k] + goals[gi][1] <= bound:
            cands.append((int(Bk.cost[k] + goals[gi][1]), goals[gi][2](Bk.expr(k))))
    LAMS = ["(+)", "(-)", "(-)", "(*)"]
    out = np.zeros((cap, 4), dtype=np.int64)
    for g, cw, wrap in goals:
        if np.any(g[0::W] < 0):
            continue
        k = join_all(0, Bk.n, Bk.V, Bk.cost, g, HWEIGHTS, Bk.index, cw, bound, out, cap)
        for t, a_i, b_i, lam in out[:k]:
            args = (Bk.expr(b_i), Bk.expr(a_i)) if lam == 2 else (Bk.expr(a_i), Bk.expr(b_i))
            cands.append((int(t), wrap(("app", ("ZipWith", LAMS[lam]), args))))
    seen, res = set(), []
    for c, e in sorted(cands, key=lambda x: x[0]):
        k = repr(e)
        if k not in seen:
            seen.add(k); res.append((c, e))
    return res
