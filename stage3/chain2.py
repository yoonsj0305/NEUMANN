"""Discovery chain (design chat, exploratory, 2026-12-02).

Three families, tasks whose short programs need programs the system itself discovered earlier.
Initial library: teacher-free modules only (TF-0 add/mul1/copy/reverse, binary_addition found by W from data).
Solver per task (unchanged across tasks): top-level CEGIS enumeration (size <= 6) then data-driven fold
decomposition (body <= 7).  Accepted programs (select >= 0.999) become library modules immediately ("expr" modules).
Fix-point passes over a shuffled task order until nothing new is solved.  Control: same, but nothing is admitted.
Judged on much longer inputs than were ever seen (exact match per example).
"""
import sys
import json
import time
import random
import argparse
import itertools

sys.path.insert(0, ".")
import ext1
import fold_decomp as F
import plan as PL
import plan2 as PL2
from ext1 import (setup, load_modules, Module, LIB_CTX, OUT, eval_expr, show, size, env_of_prompt, segments)

DIG = [str(i) for i in range(10)]
TOP_SIZE = 6
VOC = None


def lsb(n, base):
    s = []
    while True:
        s.append(str(n % base)); n //= base
        if n == 0:
            return s


def rnum(r, nd, base):
    if nd == 1:
        return r.randrange(base)
    return r.randrange(base ** (nd - 1), base ** nd)


# ------------------------------------------------------------------ tasks: (prompt tokens, answer tokens)
def t_mul(base):
    def g(r, lo, hi):
        a, b = rnum(r, r.randint(lo, hi), base), rnum(r, r.randint(lo, hi), base)
        return ["<bos>"] + lsb(a, base) + ["*"] + lsb(b, base) + ["="], lsb(a * b, base)
    return g


def t_mul3(base):
    def g(r, lo, hi):
        a, b, c = (rnum(r, r.randint(lo, hi), base) for _ in range(3))
        return (["<bos>"] + lsb(a, base) + ["*"] + lsb(b, base) + ["*"] + lsb(c, base) + ["="], lsb(a * b * c, base))
    return g


def t_sumsq(base):
    def g(r, lo, hi):
        a, b = rnum(r, r.randint(lo, hi), base), rnum(r, r.randint(lo, hi), base)
        return ["<bos>"] + lsb(a, base) + ["+"] + lsb(b, base) + ["="], lsb(a * a + b * b, base)
    return g


def t_pal(depth):
    def g(r, lo, hi):
        x = [str(r.randrange(10)) for _ in range(r.randint(lo, hi))]
        y = list(x)
        for _ in range(depth):
            y = y + y[::-1]
        return ["<bos>"] + x + ["="], y
    return g


def t_mul4(base):
    def g(r, lo, hi):
        v = [rnum(r, r.randint(lo, hi), base) for _ in range(4)]
        p = ["<bos>"]
        for i, x in enumerate(v):
            p += (["*"] if i else []) + lsb(x, base)
        return p + ["="], lsb(v[0] * v[1] * v[2] * v[3], base)
    return g


def t_poly(base):
    def g(r, lo, hi):
        a, b, c = (rnum(r, r.randint(lo, hi), base) for _ in range(3))
        return (["<bos>"] + lsb(a, base) + ["*"] + lsb(b, base) + ["+"] + lsb(c, base) + ["="], lsb(a * b + c, base))
    return g


def t_sqplus(base):
    def g(r, lo, hi):
        a, b = rnum(r, r.randint(lo, hi), base), rnum(r, r.randint(lo, hi), base)
        return ["<bos>"] + lsb(a, base) + ["+"] + lsb(b, base) + ["="], lsb(a * a + b, base)
    return g


def t_cube(base):
    def g(r, lo, hi):
        a = rnum(r, r.randint(lo, hi), base)
        return ["<bos>"] + lsb(a, base) + ["="], lsb(a ** 3, base)
    return g


def t_str(fn):
    def g(r, lo, hi):
        x = [str(r.randrange(10)) for _ in range(r.randint(lo, hi))]
        return ["<bos>"] + x + ["="], fn(x)
    return g


PAL = lambda x: x + x[::-1]                                   # noqa: E731

TASKS = {
    "dec_mul": (t_mul(10), (1, 3), (4, 5), [(8, 12), (20, 30)]),
    "dec_mul3": (t_mul3(10), (1, 2), (3, 4), [(6, 10), (15, 25)]),
    "dec_sumsq": (t_sumsq(10), (1, 3), (4, 5), [(8, 12), (20, 30)]),
    "bin_mul": (t_mul(2), (1, 5), (7, 9), [(15, 25), (40, 80)]),
    "bin_mul3": (t_mul3(2), (1, 4), (6, 8), [(12, 20), (30, 60)]),
    "bin_sumsq": (t_sumsq(2), (1, 5), (7, 9), [(15, 25), (40, 80)]),
    "pal1": (t_pal(1), (1, 5), (6, 9), [(20, 40), (80, 120)]),
    "pal2": (t_pal(2), (1, 5), (6, 9), [(20, 40), (80, 120)]),
    "pal3": (t_pal(3), (1, 4), (5, 7), [(15, 30), (50, 80)]),
}
# held-out chains (written to the repo before any run; engine frozen at a1fb623)
HELD_OUT = {
    "dec_mul4": (t_mul4(10), (1, 2), (2, 3), [(5, 8), (10, 15)]),
    "dec_sqplus": (t_sqplus(10), (1, 3), (4, 5), [(8, 12), (20, 30)]),
    "dec_cube": (t_cube(10), (1, 3), (4, 5), [(8, 12), (15, 25)]),
    "bin_mul4": (t_mul4(2), (1, 4), (5, 7), [(10, 16), (25, 40)]),
    "bin_poly": (t_poly(2), (1, 5), (7, 9), [(15, 25), (40, 80)]),
    "pal4": (t_pal(4), (1, 4), (5, 7), [(10, 20), (30, 50)]),
    "str_dup": (t_str(lambda x: x + x), (1, 5), (6, 9), [(20, 40), (80, 120)]),
    "str_dup_pal": (t_str(lambda x: PAL(x) + PAL(x)), (1, 5), (6, 9), [(20, 40), (80, 120)]),
    "str_pal_dup": (t_str(lambda x: PAL(x + x)), (1, 5), (6, 9), [(20, 40), (80, 120)]),
}
TASKS.update(HELD_OUT)
# fresh held-out set 2 (written before any run of the engine frozen with experience-based relevance)
HELD_OUT2 = {
    "bin_cube": (t_cube(2), (1, 5), (6, 8), [(10, 16), (25, 40)]),
    "bin_sqplus": (t_sqplus(2), (1, 5), (7, 9), [(15, 25), (40, 80)]),
    "bin_dpoly": (None, (1, 4), (5, 7), [(10, 16), (25, 40)]),
    "dec_poly": (t_poly(10), (1, 3), (4, 5), [(8, 12), (20, 30)]),
    "dec_sq": (None, (1, 3), (4, 5), [(8, 12), (20, 30)]),
    "dec_quad": (None, (1, 2), (3, 4), [(5, 8), (10, 15)]),
    "str_trip": (t_str(lambda x: x + x + x), (1, 5), (6, 9), [(20, 40), (80, 120)]),
    "str_rev_dup": (t_str(lambda x: x[::-1] + x[::-1]), (1, 5), (6, 9), [(20, 40), (80, 120)]),
    "str_pal_rev": (t_str(lambda x: PAL(x[::-1])), (1, 5), (6, 9), [(20, 40), (80, 120)]),
}


def t_dpoly(base):
    def g(r, lo, hi):
        a, b, c, d = (rnum(r, r.randint(lo, hi), base) for _ in range(4))
        p = ["<bos>"] + lsb(a, base) + ["*"] + lsb(b, base) + ["+"] + lsb(c, base) + ["*"] + lsb(d, base) + ["="]
        return p, lsb(a * b + c * d, base)
    return g


def t_pow(base, k):
    def g(r, lo, hi):
        a = rnum(r, r.randint(lo, hi), base)
        return ["<bos>"] + lsb(a, base) + ["="], lsb(a ** k, base)
    return g


HELD_OUT2["bin_dpoly"] = (t_dpoly(2),) + HELD_OUT2["bin_dpoly"][1:]
HELD_OUT2["dec_sq"] = (t_pow(10, 2),) + HELD_OUT2["dec_sq"][1:]
HELD_OUT2["dec_quad"] = (t_pow(10, 4),) + HELD_OUT2["dec_quad"][1:]
TASKS.update(HELD_OUT2)


def t_fn(base, fmt_ops, fn):
    """generic arithmetic task: operands joined by fmt_ops, answer fn(*operands)"""
    def g(r, lo, hi):
        v = [rnum(r, r.randint(lo, hi), base) for _ in range(len(fmt_ops) + 1)]
        p = ["<bos>"] + lsb(v[0], base)
        for op, x in zip(fmt_ops, v[1:]):
            p += [op] + lsb(x, base)
        return p + ["="], lsb(fn(*v), base)
    return g


# fresh held-out set 3 (written before any run of the engine frozen with knowledge control)
HELD_OUT3 = {
    "dec_cubeplus": (t_fn(10, "+", lambda a, b: a ** 3 + b), (1, 2), (3, 4), [(5, 8), (10, 15)]),
    "dec_sq3": (t_fn(10, "++", lambda a, b, c: a * a + b * b + c * c), (1, 3), (4, 5), [(8, 12), (20, 30)]),
    "dec_dpoly": (t_fn(10, "*+*", lambda a, b, c, d: a * b + c * d), (1, 2), (3, 4), [(6, 10), (15, 25)]),
    "bin_quad": (t_pow(2, 4), (1, 4), (5, 7), [(8, 14), (20, 30)]),
    "bin_mulsq": (t_fn(2, "*", lambda a, b: (a * b) ** 2), (1, 4), (5, 7), [(8, 14), (20, 30)]),
    "bin_poly3": (t_fn(2, "**+", lambda a, b, c, d: a * b * c + d), (1, 4), (5, 7), [(10, 16), (25, 40)]),
    "str_rev_trip": (t_str(lambda x: x[::-1] + x + x), (1, 5), (6, 9), [(20, 40), (80, 120)]),
    "str_pal_rev2": (t_str(lambda x: PAL(x) + x[::-1]), (1, 5), (6, 9), [(20, 40), (80, 120)]),
    "str_quad": (t_str(lambda x: x + x + x + x), (1, 5), (6, 9), [(20, 40), (80, 120)]),
}
TASKS.update(HELD_OUT3)
def t_strk(k, fn):
    def g(r, lo, hi):
        segs = [[str(r.randrange(10)) for _ in range(r.randint(lo, hi))] for _ in range(k)]
        p = ["<bos>"]
        for i, sg in enumerate(segs):
            p += (["+"] if i else []) + sg
        return p + ["="], fn(*segs)
    return g


# transfer set (written before any run with schema transfer): binary targets whose structure exists only in the
# decimal domain, decimal targets whose structure exists only in the binary domain
TRANSFER = {
    "bin_cubeplus": (t_fn(2, "+", lambda a, b: a ** 3 + b), (1, 4), (5, 7), [(8, 14), (20, 30)]),
    "bin_sq3": (t_fn(2, "++", lambda a, b, c: a * a + b * b + c * c), (1, 5), (7, 9), [(15, 25), (40, 80)]),
    "bin_prod4": (t_mul4(2), (1, 4), (5, 7), [(10, 16), (25, 40)]),
    "dec_poly3": (t_fn(10, "**+", lambda a, b, c, d: a * b * c + d), (1, 2), (3, 4), [(5, 8), (10, 15)]),
    "dec_mulsq": (t_fn(10, "*", lambda a, b: (a * b) ** 2), (1, 2), (3, 4), [(5, 8), (10, 15)]),
}
TASKS.update(TRANSFER)
# semantically distant transfer set (written before any run with role transfer):
# string targets whose structure exists only in arithmetic programs, arithmetic targets whose structure exists
# only in string programs
ROLE_SET = {
    "str_cat4": (t_strk(4, lambda a, b, c, d: a + b + c + d), (1, 4), (5, 7), [(10, 20), (30, 50)]),
    "str_xxyy": (t_strk(2, lambda a, b: a + a + b + b), (1, 5), (6, 9), [(20, 40), (80, 120)]),
    "str_xypz": (t_strk(3, lambda a, b, c: a + b + c + c[::-1]), (1, 4), (5, 7), [(10, 20), (30, 50)]),
    "str_yxxx": (t_strk(2, lambda a, b: b + a + a + a), (1, 5), (6, 9), [(20, 40), (80, 120)]),
    "dec_pow8": (t_pow(10, 8), (1, 1), (2, 2), [(3, 4), (5, 6)]),
    "bin_pow8": (t_pow(2, 8), (1, 4), (5, 6), [(7, 10), (12, 16)]),
    "bin_pow16": (t_pow(2, 16), (1, 3), (4, 5), [(6, 8), (9, 12)]),
}
TASKS.update(ROLE_SET)
# metacognition set (written before any run of the frozen scheduler): tasks that call for different strategies
META_SET = {
    "dec_pow8b": (t_pow(10, 8), (1, 2), (2, 3), [(4, 5), (6, 8)]),
    "dec_pow16": (t_pow(10, 16), (1, 1), (2, 2), [(3, 3), (4, 4)]),
    "dec_pow6": (t_pow(10, 6), (1, 2), (3, 3), [(4, 6), (8, 10)]),
    "dec_mul5": (t_fn(10, "****", lambda a, b, c, d, e: a * b * c * d * e), (1, 2), (2, 3), [(4, 6), (8, 10)]),
    "bin_x3y": (t_fn(2, "*", lambda a, b: a ** 3 * b), (1, 4), (5, 7), [(8, 14), (20, 30)]),
    "bin_sq4": (t_fn(2, "+++", lambda a, b, c, d: a * a + b * b + c * c + d * d), (1, 4), (5, 7), [(10, 16), (25, 40)]),
    "str_rev4": (t_str(lambda x: x[::-1] * 4), (1, 5), (6, 9), [(20, 40), (80, 120)]),
    "str_pal_cat": (t_strk(2, lambda a, b: PAL(a) + PAL(b)), (1, 5), (6, 9), [(20, 40), (80, 120)]),
    "str_xyyx": (t_strk(2, lambda a, b: a + b + b + a), (1, 5), (6, 9), [(20, 40), (80, 120)]),
}
TASKS.update(META_SET)
# fresh set for abstract planning (written before any run of chain2 with --plan 1)
META2 = {
    "dec_pow12": (t_pow(10, 12), (1, 1), (2, 2), [(3, 3), (4, 4)]),
    "dec_pow9": (t_pow(10, 9), (1, 2), (2, 3), [(4, 5), (6, 8)]),
    "dec_mul6": (t_fn(10, "*****", lambda a, b, c, d, e, f: a * b * c * d * e * f), (1, 2), (2, 3), [(4, 6), (8, 10)]),
    "dec_sqsum": (t_fn(10, "+", lambda a, b: (a + b) ** 2), (1, 3), (4, 5), [(8, 12), (20, 30)]),
    "bin_pow12": (t_pow(2, 12), (1, 3), (4, 5), [(6, 8), (9, 12)]),
    "bin_x2y2": (t_fn(2, "*", lambda a, b: a * a * b * b), (1, 4), (5, 7), [(8, 14), (20, 30)]),
    "bin_cubesum": (t_fn(2, "+", lambda a, b: a ** 3 + b ** 3), (1, 4), (5, 7), [(8, 14), (20, 30)]),
    "str_revpal": (t_str(lambda x: x[::-1] + x), (1, 5), (6, 9), [(20, 40), (80, 120)]),
    "str_x3y": (t_strk(2, lambda a, b: a + a + a + b), (1, 5), (6, 9), [(20, 40), (80, 120)]),
    "str_yrevx": (t_strk(2, lambda a, b: b + a[::-1]), (1, 5), (6, 9), [(20, 40), (80, 120)]),
}
TASKS.update(META2)
# fresh set for the deletion test (written before any run on it)
META3 = {
    "dec_pow10": (t_pow(10, 10), (1, 2), (2, 3), [(4, 5), (6, 7)]),
    "dec_x3y2": (t_fn(10, "*", lambda a, b: a ** 3 * b * b), (1, 2), (2, 3), [(4, 6), (8, 10)]),
    "dec_sumsq4": (t_fn(10, "+++", lambda a, b, c, d: a * a + b * b + c * c + d * d), (1, 3), (4, 5), [(8, 12), (20, 30)]),
    "dec_mulsq2": (t_fn(10, "*", lambda a, b: (a * b) ** 2), (1, 2), (2, 3), [(4, 6), (8, 10)]),
    "bin_pow6": (t_pow(2, 6), (1, 4), (5, 6), [(8, 12), (16, 24)]),
    "bin_xy3": (t_fn(2, "*", lambda a, b: a * b ** 3), (1, 4), (5, 7), [(8, 14), (20, 30)]),
    "bin_sqsum": (t_fn(2, "+", lambda a, b: (a + b) ** 2), (1, 4), (5, 7), [(8, 14), (20, 30)]),
    "bin_sum4": (t_fn(2, "+++", lambda a, b, c, d: a + b + c + d), (1, 4), (5, 7), [(8, 14), (20, 30)]),
    "str_xrevy": (t_strk(2, lambda a, b: a + b[::-1]), (1, 5), (6, 9), [(20, 40), (80, 120)]),
    "str_xxrev": (t_str(lambda x: x + x + x[::-1]), (1, 5), (6, 9), [(20, 40), (80, 120)]),
    "str_yxy": (t_strk(2, lambda a, b: b + a + b), (1, 5), (6, 9), [(20, 40), (80, 120)]),
    "str_revcat": (t_strk(2, lambda a, b: (a + b)[::-1]), (1, 5), (6, 9), [(20, 40), (80, 120)]),
}
TASKS.update(META3)
# audit tasks: each targets one refuted invariant (written 2026-12-03 from the analysis, before any run on them)
AUDIT = {
    "aud_dec_pow64": (t_pow(10, 64), (1, 1), (2, 2), [(3, 3), (4, 4)]),          # x^64 == x^4 (mod 1001)
    "aud_bin_pow64": (t_pow(2, 64), (1, 4), (5, 6), [(8, 10), (12, 14)]),
    "aud_bin_x61": (t_pow(2, 61), (1, 4), (5, 6), [(8, 10), (12, 14)]),           # x^61 == x (mod 1001)
    "aud_bin_mul3add": (t_fn(2, "*+", lambda a, b, c: a * (b * c) * (b + c)), (1, 4), (5, 7), [(8, 14), (20, 30)]),  # needs * inversion
    "aud_dec_mul3add": (t_fn(10, "*+", lambda a, b, c: a * (b * c) * (b + c)), (1, 2), (2, 3), [(4, 5), (6, 8)]),
}
TASKS.update(AUDIT)


# representation family (2026-12-04, written before any run on it): the computation is in the language, the
# representation is not (base change, most-significant-digit-first), plus two genuinely new folds
def t_rep(in_base, out_base, k, fn, in_msb=False, out_msb=False, sep="+"):
    def enc(x, b, msb):
        d = lsb(x, b)
        return d[::-1] if msb else d
    def g(r, lo, hi):
        v = [rnum(r, r.randint(lo, hi), in_base) for _ in range(k)]
        p = ["<bos>"] + enc(v[0], in_base, in_msb)
        for x in v[1:]:
            p += [sep] + enc(x, in_base, in_msb)
        return p + ["="], enc(fn(*v), out_base, out_msb)
    return g


REP = {
    "rep_bin2dec": (t_rep(2, 10, 1, lambda a: a), (1, 6), (7, 9), [(12, 16), (20, 30)]),
    "rep_dec2bin": (t_rep(10, 2, 1, lambda a: a), (1, 2), (3, 3), [(4, 5), (6, 8)]),
    "rep_msb_mul": (t_rep(10, 10, 2, lambda a, b: a * b, True, True, "*"), (1, 2), (2, 3), [(4, 5), (6, 8)]),
    "rep_msb_sq": (t_rep(2, 2, 1, lambda a: a * a, True, True), (1, 4), (5, 7), [(8, 14), (20, 30)]),
    "rep_revmul": (t_rep(10, 10, 2, lambda a, b: a * b, False, True, "*"), (1, 2), (2, 3), [(4, 5), (6, 8)]),
    "rep_bin2dec_sq": (t_rep(2, 10, 1, lambda a: a * a), (1, 6), (7, 9), [(12, 16), (20, 30)]),
    "rep_digsum": (t_rep(10, 10, 1, lambda a: sum(int(c) for c in str(a))), (1, 4), (5, 6), [(10, 20), (40, 60)]),
    "rep_popcount": (t_rep(2, 2, 1, lambda a: bin(a).count("1")), (1, 6), (7, 9), [(12, 20), (30, 50)]),
}
TASKS.update(REP)
KIND = dict({d: "digit" for d in DIG}, **{"*": "op", "+": "op", "=": "=", "<bos>": "other"})


class ChainTask:
    """duck-types ext1.TaskData for fold_decomp"""
    def __init__(self, name, seed=0, n_fit=30000, n_sel=2000):
        gen, fit_r, sel_r, self.ood = TASKS[name]
        r = random.Random(f"{name}:{seed}")
        self.task, self.gen, self.kind = name, gen, KIND
        self.fit_s = [tuple(map(tuple, gen(r, *fit_r))) for _ in range(n_fit)]
        self.sel_s = [tuple(map(tuple, gen(r, *sel_r))) for _ in range(n_sel)]
        self.k = max(1, len(segments(self.fit_s[0][0][1:-1], KIND)))
        self.symbols = sorted({t for p, _ in self.fit_s[:2000] for t in p if KIND.get(t) == "digit"})
        self.fmt = ext1.module_format([list(p) for p, _ in self.fit_s[:2000]], KIND)


def envp(prompt, kind, k):
    env = env_of_prompt(prompt, kind, k)
    if k < 2:
        env = dict(env, X=(env["x"],))
    return env


F.env_of_prompt = envp
F.enumerate_body.__defaults__ = (8, 500_000, print)     # memory cap (7 GB machine)


def clear_memos(lib):
    for m in lib.values():
        m.memo.clear()
ext1.env_of_prompt = envp


# ------------------------------------------------------------------ module input contract (read from each module's own data)
def input_contract(module, voc, n=20000):
    """symbols that never end an input segment of length > 1 in the module's training prompts.
    Such a trailing symbol carries no information for that module, so calls trim it (keeping one symbol)."""
    import tf0
    T = voc.T
    kind = None
    try:
        import e_tasks as E
        kind = E.kind_of_token(module.data["task"])
    except Exception:
        kind = None
    ends, seen = set(), set()
    for p, a, _ in tf0.training(module.data["task"], n):
        toks = [T.VOCAB[i] for i in p]
        body = [t for t in toks if t not in ("<bos>", "=")]
        segs, cur = [], []
        for t in body:
            if t == module.fmt.get("op") or (kind and kind.get(t) == "op"):
                segs.append(cur); cur = []
            else:
                cur.append(t)
        segs.append(cur)
        for sg in segs:
            seen.update(sg)
            if len(sg) > 1:
                ends.add(sg[-1])
    return sorted(seen - ends)


def apply_contracts(lib, voc, log=print):
    for name, m in lib.items():
        if m.kind == "expr" or getattr(m, "_contract", None) is not None:
            continue
        strip = set(input_contract(m, voc))
        m._contract = strip
        if not strip:
            continue
        orig = m.call_many

        def call_many(arg_list, orig=orig, strip=strip):
            norm = []
            for args in arg_list:
                na = []
                for a in args:
                    a = list(a) if a is not None else a
                    if a is not None:
                        while len(a) > 1 and a[-1] in strip:
                            a.pop()
                    na.append(tuple(a) if a is not None else a)
                norm.append(tuple(na))
            return orig(norm)
        m.call_many = call_many
        log(f"contract {name}: trims trailing {sorted(strip)}")


def select_acc(td, outs):
    return sum(o is not None and tuple(o) == tuple(y) for o, (_, y) in zip(outs, td.sel_s)) / len(td.sel_s)


EXPERIENCE = {}            # (input alphabet, single segment?) -> {module: times called in an accepted solution}


def exp_key(td):
    return (frozenset(td.symbols), td.k == 1)
USE_EXPERIENCE = True


def module_alphabet(m, voc):
    """input alphabet the module was learned on (table: its training task; expr: the task it was discovered on)"""
    if getattr(m, "_alpha", None) is not None:
        return m._alpha
    if m.kind == "expr":
        m._alpha = frozenset(getattr(m, "_task_alpha", ()))
        return m._alpha
    import tf0
    T = voc.T
    seen = set()
    for p, a, _ in tf0.training(m.data["task"], 3000):
        seen.update(t for t in (T.VOCAB[i] for i in p) if KIND.get(t) == "digit")
    m._alpha = frozenset(seen)
    return m._alpha


def evidence(td, lib, act, n=60):
    """evidence from the current task: does the module's output on this task's inputs explain part of the target?
    content: output appears verbatim inside the target; form: output length within 1 of the target length."""
    pairs = [(envp(p, td.kind, td.k), tuple(y)) for p, y in td.fit_s[:400]]
    pairs = [(e, y) for e, y in pairs if len(e["X"]) == td.k][:n]
    ev = {}
    for name, m in act.items():
        a = m.arity
        args = [tuple(((list(e["X"]) if td.k > 1 else [e["x"]]) * a)[:a]) for e, _ in pairs]
        try:
            outs = m.call_many(args)
        except Exception:
            ev[name] = 0.0
            continue
        hit = 0
        for o, (_, y) in zip(outs, pairs):
            if o is None or len(o) == 0:
                continue
            o = tuple(o)
            content = len(o) >= 2 and any(y[i:i + len(o)] == o for i in range(len(y) - len(o) + 1))
            hit += content
        ev[name] = hit / max(1, len(pairs))
    return ev


BASE_NAMES = ("add", "mul1", "copy", "reverse", "binary_addition")
SCHEMAS = []               # (schema expr with module holes, source task, source experience key)
USE_SCHEMAS = False


def abstract(e, names):
    """replace every module name by a hole; equal names share a hole (structure without parts)"""
    if not isinstance(e, tuple):
        return e
    if e and e[0] == "call":
        nm = e[1]
        if nm not in names:
            names.append(nm)
        return ("call", ("H", names.index(nm))) + tuple(abstract(a, names) for a in e[2:])
    return tuple(abstract(a, names) for a in e)


def hole_arity(sch, out):
    if isinstance(sch, tuple):
        if sch and sch[0] == "call" and isinstance(sch[1], tuple) and sch[1][0] == "H":
            out[sch[1][1]] = len(sch) - 2
        for a in sch:
            hole_arity(a, out)
    return out


def max_x(sch):
    m = -1
    if isinstance(sch, tuple):
        if len(sch) == 2 and sch[0] == "X" and isinstance(sch[1], int):
            return sch[1]
        for a in sch:
            m = max(m, max_x(a))
    return m


def fill(sch, binding):
    if isinstance(sch, tuple):
        if sch and sch[0] == "call" and isinstance(sch[1], tuple) and sch[1][0] == "H":
            return ("call", binding[sch[1][1]]) + tuple(fill(a, binding) for a in sch[2:])
        return tuple(fill(a, binding) for a in sch)
    return sch


def mine_schemas(solved_programs):
    """solved_programs: [(task, expr)] -> schemas from programs that call at least one module"""
    seen = set()
    for task, e in solved_programs:
        names = []
        sch = abstract(e, names)
        if not names:
            continue
        k = repr(sch)
        if k in seen:
            continue
        seen.add(k)
        td = ChainTask(task, n_fit=200, n_sel=10)
        SCHEMAS.append((sch, task, exp_key(td)))


# ------------------------------------------------------------------ role schemas (semantically distant transfer)
ROLE_SCHEMAS = []          # (role skeleton, source task, source family)
USE_ROLES = False


def family(task):
    return "arith" if task.startswith(("dec_", "bin_")) else "string"


def role_abstract(e):
    """two-argument operations (modules or concat) -> combine hole 'B'; one-argument modules -> transform hole 'U';
    equal operations share a hole index"""
    names = []
    def go(x):
        if not isinstance(x, tuple):
            return x
        if x and x[0] == "call" and len(x) in (3, 4):
            nm = x[1]
            if nm not in names:
                names.append(nm)
            tag = "U" if len(x) == 3 else "B"
            return (tag, names.index(nm)) + tuple(go(a) for a in x[2:])
        if x and x[0] == "concat" and len(x) == 3:
            if "<concat>" not in names:
                names.append("<concat>")
            return ("B", names.index("<concat>"), go(x[1]), go(x[2]))
        return tuple(go(a) for a in x)
    return go(e), len(names)


def role_fill(sk, bind):
    """bind: hole -> ('mod', name, arity) | ('concat',) ; diagonal adaptation U(e) <-> B(e, e)"""
    if not isinstance(sk, tuple):
        return sk
    if sk and sk[0] in ("U", "B") and isinstance(sk[1], int):
        args = [role_fill(a, bind) for a in sk[2:]]
        b = bind[sk[1]]
        if sk[0] == "B" and len(args) == 2 and args[0] == args[1] and b[0] == "mod" and b[2] == 1:
            return ("call", b[1], args[0])                         # self-combine -> self-transform
        if sk[0] == "U" and len(args) == 1 and (b[0] == "concat" or (b[0] == "mod" and b[2] == 2)):
            return ("concat", args[0], args[0]) if b[0] == "concat" else ("call", b[1], args[0], args[0])
        if b[0] == "concat" and len(args) == 2:
            return ("concat", args[0], args[1])
        if b[0] == "mod" and b[2] == len(args):
            return ("call", b[1]) + tuple(args)
        return None
    out = []
    for a in sk:
        v = role_fill(a, bind)
        if v is None and a is not None:
            return None
        out.append(v)
    return tuple(out)


def role_stage(td, act, ranked, log, per_hole=5, budget=90.0):
    t0 = time.process_time()
    fam = family(td.task)
    envs = [envp(p, td.kind, td.k) for p, _ in td.sel_s]
    probe = list(range(24))
    opts = [("concat",)] + [("mod", n, act[n].arity) for n in ranked if act[n].arity in (1, 2)][:per_hole + 3]
    tried = 0
    def rsize(x):
        return 1 + sum(rsize(a) for a in x[1:] if isinstance(a, tuple)) if isinstance(x, tuple) else 0
    for sk, nh, src, sfam in sorted(ROLE_SCHEMAS, key=lambda t: rsize(t[0])):
        if sfam == fam or max_x(sk) >= max(td.k, 1):
            continue                                     # only structure from the other semantic family
        for combo in itertools.product(opts, repeat=nh):
            if time.process_time() - t0 > budget:
                return None, 0.0, tried
            e = role_fill(sk, dict(enumerate(combo)))
            if e is None:
                continue
            tried += 1
            try:
                p2 = eval_expr(e, [envs[i] for i in probe[:2]], act)
                if not all(o is not None and tuple(o) == tuple(td.sel_s[i][1]) for o, i in zip(p2, probe[:2])):
                    continue
                po = eval_expr(e, [envs[i] for i in probe], act)
                if not all(o is not None and tuple(o) == tuple(td.sel_s[i][1]) for o, i in zip(po, probe)):
                    continue
                acc = select_acc(td, eval_expr(e, envs, act))
            except Exception:
                continue
            if acc >= 0.999:
                log(f"  role schema from {src} ({sfam}): {show(e)} select {acc:.4f} ({tried} candidates)")
                return e, acc, tried
    return None, 0.0, tried


def schema_stage(td, act, ranked, log, per_hole=6, cap=4000, budget=60.0):
    """transfer: fill structures discovered in OTHER domains with this domain's modules"""
    t0 = time.process_time()
    key = exp_key(td)
    envs = [envp(p, td.kind, td.k) for p, _ in td.sel_s]
    probe = list(range(24))
    penvs = [envs[i] for i in probe]
    tried = 0
    for sch, src, skey in sorted(SCHEMAS, key=lambda t: size(t[0]) if True else 0):
        if skey == key:
            continue                                     # only structure from other domains counts as transfer
        if max_x(sch) >= max(td.k, 1) or (td.k == 1 and max_x(sch) >= 0 and False):
            continue
        ar = hole_arity(sch, {})
        pools = []
        for h in sorted(ar):
            pools.append([n for n in ranked if act[n].arity == ar[h]][:per_hole])
        if any(not p for p in pools):
            continue
        for combo in itertools.product(*pools):
            if time.process_time() - t0 > budget:
                return None, 0.0, tried
            e = fill(sch, dict(zip(sorted(ar), combo)))
            tried += 1
            try:
                p2 = eval_expr(e, penvs[:2], act)            # two examples, then 24, then the full select set
                if not all(o is not None and tuple(o) == tuple(td.sel_s[i][1]) for o, i in zip(p2, probe[:2])):
                    continue
                po = eval_expr(e, penvs, act)
                if not all(o is not None and tuple(o) == tuple(td.sel_s[i][1]) for o, i in zip(po, probe)):
                    continue
                acc = select_acc(td, eval_expr(e, envs, act))
            except Exception:
                acc = 0.0
            if acc >= 0.999:
                log(f"  schema from {src}: {show(e)} select {acc:.4f} ({tried} candidates)")
                return e, acc, tried
            if tried >= cap:
                return None, 0.0, tried
    return None, 0.0, tried
HEDGE = True


def activate(td, lib, log, n=60, thresh=0.5):
    """selective activation from data: keep a module only if calling it on this task's own inputs is mostly defined"""
    envs = [envp(p, td.kind, td.k) for p, _ in td.fit_s[:400]]
    envs = [e for e in envs if len(e["X"]) == td.k][:n]
    act = {}
    for name, m in lib.items():
        a = m.arity
        def segs(e):
            xs = list(e["X"]) if td.k > 1 else [e["x"]]
            return tuple((xs * a)[:a])                  # repeat segments when the module takes more inputs
        args = [segs(e) for e in envs]
        try:
            outs = m.call_many(args)
        except Exception:
            continue
        rate = sum(o is not None for o in outs) / max(1, len(outs))
        if rate >= thresh:
            act[name] = m
    log(f"  active modules: {sorted(act)} (of {len(lib)})")
    return act


def solve(td, full_lib, log, max_prefix=4):
    """Occam over knowledge: search with growing prefixes of the active library ordered by
    (arity matches the task's input structure, then most recently discovered first)."""
    clear_memos(full_lib)
    act = activate(td, full_lib, log)
    order = list(full_lib)[::-1]                         # most recent first
    alpha = frozenset(td.symbols)
    exp = EXPERIENCE.get(exp_key(td), {}) if USE_EXPERIENCE else {}
    ev = evidence(td, full_lib, act) if USE_EXPERIENCE else {}
    log(f"  evidence: { {k: round(v, 2) for k, v in sorted(ev.items(), key=lambda kv: -kv[1])[:6]} }")
    ranked = sorted([n for n in order if n in act],
                    key=lambda n: (-(ev.get(n, 0) >= 0.5),                              # evidence from this task first
                                   -exp.get(n, 0),                                   # then experience on this input kind
                                   module_alphabet(act[n], VOC) != alpha,             # learned on the same alphabet
                                   act[n].arity != max(td.k, 1), order.index(n)))
    # innate fallback: the same ranking restricted to the initial (innate) modules, without experience
    innate = sorted([n for n in order if n in act and n in BASE_NAMES],
                    key=lambda n: (module_alphabet(act[n], VOC) != alpha, act[n].arity != max(td.k, 1), order.index(n)))
    t0 = time.process_time()
    if USE_ROLES and ROLE_SCHEMAS:
        e, acc, ntry = role_stage(td, act, ranked, log)
        log(f"  role stage: {ntry} candidates, {'hit' if e is not None else 'no hit'}")
        if e is not None:
            return e, acc, time.process_time() - t0, "role"
    if USE_SCHEMAS and SCHEMAS:
        e, acc, ntry = schema_stage(td, act, ranked, log)
        log(f"  schema stage: {ntry} candidates, {'hit' if e is not None else 'no hit'}")
        if e is not None:
            return e, acc, time.process_time() - t0, "schema"
    tried = set()
    for p in range(1, min(max_prefix, len(ranked)) + 1):
        branches = [ranked[:p]]
        if HEDGE and USE_EXPERIENCE and p <= len(innate):
            branches.append(innate[:p])                  # hedge: experience can be wrong
        for br in branches:
            sub = {n: act[n] for n in br}
            key = tuple(sorted(sub))
            if key in tried:
                continue
            tried.add(key)
            log(f"  knowledge prefix {p}: {list(sub)}")
            e, acc, how = _search(td, sub, full_lib, log)
            if e is not None:
                return e, acc, time.process_time() - t0, how
    return None, 0.0, time.process_time() - t0, None


def _search(td, lib, full_lib, log):
    global TOP_SIZE
    # stage 1: top-level CEGIS on fit examples
    exs = []
    for p, y in td.fit_s:
        env = envp(p, td.kind, td.k)
        if len(env["X"]) == td.k:
            exs.append((env, tuple(y)))
        if len(exs) >= 400:
            break
    st = {}
    try:
        body = F.enumerate_body_cegis(exs, lib, td.symbols, td.k, max_size=TOP_SIZE, stats=st)
    except MemoryError:
        clear_memos(full_lib); import gc; gc.collect(); body = None; log("  top-level: memory limit, moving on")
    if body is not None:
        acc = select_acc(td, eval_expr(body, [envp(p, td.kind, td.k) for p, _ in td.sel_s], lib))
        log(f"  top-level: {show(body)} select {acc:.4f} {st}")
        if acc >= 0.999:
            return body, acc, "top"
    # stage 2: data-driven fold decomposition (+ CEGIS)
    for ms in range(5, 9):
        for name, j, mode in F.list_sources(td.k):
            bex = F.body_examples(td, j, mode, max_ex=200)
            if len(bex) < 20:
                continue
            clear_memos(full_lib)
            try:
                b = F.enumerate_body_cegis(bex, lib, td.symbols, td.k, max_size=ms, stats={})
            except MemoryError:
                clear_memos(full_lib); import gc; gc.collect(); b = None; log(f"  fold size {ms}: memory limit")
            if b is None:
                continue
            envs = [envp(p, td.kind, td.k) for p, _ in td.sel_s]
            for init in [("const", c) for c in td.symbols] + [("X", i) for i in range(td.k)]:
                e = ("fold", b, init, F.list_expr(j, mode))
                acc = select_acc(td, eval_expr(e, envs, lib))
                if acc >= 0.999:
                    log(f"  fold: {show(e)} select {acc:.4f}")
                    return e, acc, "fold"
    return None, 0.0, None


# ------------------------------------------------------------------ metacognition: strategy (= abstraction level) choice
STRAT_EXP = {}             # experience key -> {strategy: successes}
USE_META = False
STRATEGIES = ("search", "schema", "role", "plan")   # no abstraction / same-meaning skeleton / role skeleton / abstract plan
USE_PLAN = False
USE_SEARCH = True


def _run_strategy(name, td, lib, act, ranked, innate, budget, log):
    t0 = time.process_time()
    if name == "schema":
        if not (SCHEMAS and USE_SCHEMAS):
            return None, 0.0
        e, acc, _ = schema_stage(td, act, ranked, lambda *a: None, budget=budget)
        return e, acc
    if name == "plan":
        if not USE_PLAN:
            return None, 0.0
        e, acc, _ = PL.plan(td, act, envp, lambda *a: None, budget=budget)
        return e, acc
    if name == "role":
        if not (ROLE_SCHEMAS and USE_ROLES):
            return None, 0.0
        e, acc, _ = role_stage(td, act, ranked, lambda *a: None, budget=budget)
        return e, acc
    F.DEADLINE = t0 + budget                            # plain search under a deadline
    try:
        tried = set()
        for p in range(1, min(4, len(ranked)) + 1):
            for br in ([ranked[:p]] + ([innate[:p]] if (HEDGE and USE_EXPERIENCE and p <= len(innate)) else [])):
                sub = {n: act[n] for n in br}
                key = tuple(sorted(sub))
                if key in tried:
                    continue
                tried.add(key)
                e, acc, how = _search(td, sub, lib, lambda *a: None)
                if e is not None:
                    return e, acc
                if time.process_time() - t0 > budget:
                    return None, 0.0
        return None, 0.0
    finally:
        F.DEADLINE = None


MAX_TOTAL = 2400.0


LEAN_BUDGET = 10.0
USE_ACT = True
TASK_CPU = {}
ACT_N = 12          # inputs used to decide where a module is defined
LEN_CACHE = {}      # (module, alphabet, k) -> length self-model: learned once, reused (pure data)
ACT_CACHE = {}      # (module, alphabet, k, op) -> defined on inputs like these?


def solve_lean(td, full_lib, log):
    """one mechanism, no scheduler, no ranking, no experience: activate -> abstract plan -> refine, one fixed budget"""
    clear_memos(full_lib)
    t0 = time.process_time()
    act = activate(td, full_lib, lambda *a: None)
    e, acc, st = PL.plan(td, act, envp, lambda *a: None, budget=LEAN_BUDGET)
    log(f"  plan stats {st}")
    return e, acc, time.process_time() - t0, "plan"


def solve_lean2(td, full_lib, log):
    """exact abstraction first (residues mod M, homomorphic modules only), then the length plan, one fixed budget"""
    clear_memos(full_lib)
    t0 = time.process_time()
    key = (tuple(td.symbols), td.k, td.fmt.get("op"))
    new = {n: m for n, m in full_lib.items() if (n,) + key not in ACT_CACHE} if USE_ACT else {}
    if not USE_ACT:
        for n in full_lib:
            ACT_CACHE[(n,) + key] = True
    if new:
        a_new = activate(td, new, lambda *a: None, n=ACT_N)
        for n in new:
            ACT_CACHE[(n,) + key] = n in a_new
    act = {n: m for n, m in full_lib.items() if ACT_CACHE[(n,) + key]}
    digs = [int(t) for t in td.symbols if t.isdigit()]
    base = 2 if digs and max(digs) <= 1 else 10
    e, acc, st = PL2.plan_exact(td, act, envp, base, budget=LEAN_BUDGET)
    log(f"  exact stats {st}")
    if e is None:
        rest = max(0.5, LEAN_BUDGET - (time.process_time() - t0))
        e, acc, st = PL2.plan_seq(td, act, envp, budget=rest)
        log(f"  seq stats {st}")
    return e, acc, time.process_time() - t0, "plan2"


FALLBACK = False      # set after the pruned fixpoint converges
TASK_BUDGET = 0.0     # N07: cumulative budget per task over all rounds (0 = per call only, as in L2)
ADMIT = {}            # N05: name -> content id (sha256 of program + callee ids); names are never rebound


LEAN3_CAP = None      # L7: cap on the CPU solve_lean3 may use in this call (budget split in the fallback round)
GENERIC_FOLD = False  # L7: off (kept for reference)
REREP_SEEN = {}       # L7: (task, codec, out_rev) -> already tried (a failed re-representation is not retried)


def solve_lean3(td, full_lib, log):
    """L2 + invariant repairs: OBSERVED pruning only defers (second pass without it), cumulative per-task budget,
    memory cap, explicit UNKNOWN"""
    clear_memos(full_lib)
    t0 = time.process_time()
    left = (TASK_BUDGET - TASK_CPU.get(td.task, 0.0)) if TASK_BUDGET else LEAN_BUDGET
    if LEAN3_CAP is not None:
        left = min(left, LEAN3_CAP)
    if left <= 0:
        log("  UNKNOWN(task budget spent)")
        return None, 0.0, 0.0, "UNKNOWN(task budget)"
    act = dict(full_lib)
    digs = [int(t) for t in td.symbols if t.isdigit()]
    base = 2 if digs and max(digs) <= 1 else 10
    e, acc, st = None, 0.0, {}
    passes = (False,) if FALLBACK else (True,)       # deferred candidates only after the fast fixpoint has converged
    for prune in passes:
        rest = left - (time.process_time() - t0)
        if rest <= 0:
            break
        e, acc, st = PL2.plan_exact(td, act, envp, base, budget=rest, prune=prune)
        log(f"  exact stats {st}")
        if e is not None or st.get("faithful") is False:
            break
    if e is None and st.get("faithful") is False:
        for prune in passes:
            rest = left - (time.process_time() - t0)
            if rest <= 0:
                break
            e, acc, st = PL2.plan_seq(td, act, envp, budget=rest, prune=prune)
            log(f"  seq stats {st}")
            if e is not None:
                break
    how = "plan2" if e is not None else st.get("status", "UNKNOWN")
    return e, (acc if e is not None else 0.0), time.process_time() - t0, how


class _View:
    """the same task seen through a re-encoding of its inputs (and optionally of its output)"""
    def __init__(self, td, fit_s):
        self.task, self.kind, self.k, self.fmt = td.task + "#view", td.kind, td.k, td.fmt
        self.fit_s, self.sel_s = fit_s, fit_s[:50]
        self.symbols = sorted({t for p, y in fit_s for t in list(p) + list(y)} - {"<bos>", "=", "+", "*", "-"})


def _subst(e, codec):
    if isinstance(e, tuple) and e and e[0] in ("x", "X"):
        return ("call", codec, e)
    if isinstance(e, tuple):
        return tuple(_subst(v, codec) if isinstance(v, tuple) else v for v in e)
    return e


def _base_of(symbols):
    digs = [int(t) for t in symbols if t.isdigit()]
    return 2 if digs and max(digs) <= 1 else 10


def solve_lean7(td, full_lib, log):
    """L6, then re-representation (a unary module of the library applied to every input, output optionally reversed,
    chosen by the faithfulness test), then a new procedure by data-driven fold discovery; one cumulative budget"""
    global LEAN3_CAP
    t0 = time.process_time()
    left0 = (TASK_BUDGET - TASK_CPU.get(td.task, 0.0)) if TASK_BUDGET else LEAN_BUDGET
    LEAN3_CAP = left0 / 3 if FALLBACK else None          # fallback: the unpruned sweep gets a third, folds the rest
    try:
        e, acc, cpu, how = solve_lean3(td, full_lib, log)
    finally:
        LEAN3_CAP = None
    if e is not None:
        return e, acc, time.process_time() - t0, "plan2"
    left = (TASK_BUDGET - TASK_CPU.get(td.task, 0.0)) if TASK_BUDGET else LEAN_BUDGET
    left -= time.process_time() - t0
    # 2. re-representation (a codec is tried on a small sample first)
    n = 120
    base_rows = []
    for p, y in td.fit_s[:n]:
        env = envp(p, td.kind, td.k)
        if len(env["X"]) == td.k:
            base_rows.append((p, env, tuple(y)))
    unary = [c for c, m in sorted(full_lib.items()) if m.arity == 1]
    if CODEC_ORDER:      # cheapest structural codecs, then representations invented in this run (newest first), then the rest
        newest = {n: i for i, n in enumerate(ADMIT)}
        unary.sort(key=lambda c: (c not in ("reverse", "copy"), c not in newest, -newest.get(c, 0), c))
    for codec in unary:
        if time.process_time() - t0 > left:
            break
        m = full_lib[codec]
        try:
            segs = [list(env["X"]) if td.k > 1 else [env["x"]] for _, env, _ in base_rows]
            flat = m.call_many([(s_,) for ss in segs for s_ in ss])
        except Exception:
            continue
        if any(o is None for o in flat):
            continue
        for out_rev in (False, True):
            if (td.task, codec, out_rev) in REREP_SEEN:
                continue
            REREP_SEEN[(td.task, codec, out_rev)] = True
            rows, i = [], 0
            for (p, env, y), ss in zip(base_rows, segs):
                enc = flat[i:i + len(ss)]; i += len(ss)
                ops = [t for t in p if t in ("+", "*", "-")]
                q = ["<bos>"] + list(enc[0])
                for op, x in zip(ops, enc[1:]):
                    q += [op] + list(x)
                rows.append((q + ["="], (y[::-1] if out_rev else y)))
            view = _View(td, rows)
            b = _base_of(view.symbols)
            if not PL2.faithful(view, envp, b):
                continue
            rest = left - (time.process_time() - t0)
            if rest <= 0:
                break
            e2, acc2, st = PL2.plan_exact(view, full_lib, envp, b, budget=rest)
            log(f"  re-represented by {codec}{' + reversed output' if out_rev else ''}: {st.get('status')} {e2 is not None}")
            if e2 is None:
                continue
            cand = _subst(e2, codec)
            if out_rev:
                cand = ("call", "reverse", cand)
            envs = [env for _, env, _ in base_rows[:48]]
            outs = eval_expr(cand, envs, LIB_CTX)
            if all(o is not None and tuple(o) == y for o, (_, _, y) in zip(outs, base_rows[:48])):
                return cand, 1.0, time.process_time() - t0, "rerep"
    # 2b. mixed representation (L9): inputs read in one base, output in another; if the task is faithful under that
    # reading, the system writes its own converter examples (same number in both numerals), synthesises the converter
    # by an exact fold, admits it, and re-represents the task with it
    if INVENT_CONVERTER:
        cand = _via_converter(td, full_lib, base_rows, t0, left, log)
        if cand is not None:
            return cand, 1.0, time.process_time() - t0, "convert"
    # 2c. concept formation (L10): latent states formed from behavioural equivalence of prefixes, as a new unit
    if CONCEPTS and td.k == 1:
        cand = _via_concept(td, full_lib, t0, left, log)
        if cand is not None:
            return cand, 1.0, time.process_time() - t0, "concept"
    # 3a. new procedure, cheap: fold whose body is synthesised by the exact planner from body examples
    e3 = _exact_fold(td, full_lib, base_rows, t0, left, log)
    if e3 is not None:
        return e3, 1.0, time.process_time() - t0, "fold-exact"
    # 3b. generic fold enumeration: deleted in L7 (exact folds cover it here; it overran the budget, V15)
    if not GENERIC_FOLD or not FALLBACK:
        return None, 0.0, time.process_time() - t0, "UNKNOWN(deferred)"
    F.DEADLINE = t0 + left
    try:
        for ms in range(5, 9):
            for name, j, mode in F.list_sources(td.k):
                if time.process_time() - t0 > left:
                    raise TimeoutError
                bex = F.body_examples(td, j, mode, max_ex=200)
                if len(bex) < 20:
                    continue
                try:
                    bdy = F.enumerate_body_cegis(bex, full_lib, td.symbols, td.k, max_size=ms, stats={})
                except MemoryError:
                    clear_memos(full_lib); bdy = None
                if bdy is None:
                    continue
                envs = [env for _, env, _ in base_rows[:48]]
                for init in [("const", c) for c in td.symbols] + [("X", i) for i in range(td.k)]:
                    cand = ("fold", bdy, init, F.list_expr(j, mode))
                    outs = eval_expr(cand, envs, LIB_CTX)
                    if all(o is not None and tuple(o) == y for o, (_, _, y) in zip(outs, base_rows[:48])):
                        return cand, 1.0, time.process_time() - t0, "fold"
    except TimeoutError:
        pass
    finally:
        F.DEADLINE = None
    return None, 0.0, time.process_time() - t0, "UNKNOWN"


class _BodyView:
    def __init__(self, td, rows):
        self.task, self.kind, self.k, self.fmt = td.task + "#body", td.kind, 2, td.fmt
        self.fit_s, self.sel_s = rows, rows[:20]
        self.symbols = sorted({t for env, y in rows for t in list(env["X"][0]) + list(env["X"][1]) + list(y)})


def _ren(e):
    if isinstance(e, tuple) and e and e[0] == "X":
        return ("acc",) if e[1] == 0 else ("e",)
    if isinstance(e, tuple):
        return tuple(_ren(v) if isinstance(v, tuple) else v for v in e)
    return e


def _exact_fold(td, full_lib, base_rows, t0, left, log):
    """y = fold(body, init, list): body examples (acc, e) -> acc' come from sub-inputs that occur in the data; the body
    is a two-input task, solved by the exact planner (residues + ring inversion) when it is faithful"""
    envs = [env for _, env, _ in base_rows[:48]]
    for name, j, mode in F.list_sources(td.k):
        if time.process_time() - t0 > left:
            return None
        bex = F.body_examples(td, j, mode, max_ex=400)
        if len(bex) < 20:
            continue
        rows = [({"X": (tuple(env["acc"]), tuple(env["e"])), "x": tuple(env["acc"])}, tuple(y)) for env, y in bex]
        view = _BodyView(td, rows)
        b = _base_of(view.symbols)
        ident = lambda p, kind, k: p
        if not PL2.faithful(view, ident, b):
            continue
        body, _, st = PL2.plan_exact(view, full_lib, ident, b, budget=max(0.5, left - (time.process_time() - t0)))
        log(f"  exact fold body over {name}: {st.get('status')} {body is not None}")
        if body is None:
            continue
        body = _ren(body)
        for init in [("const", c) for c in td.symbols] + [("X", i) for i in range(td.k)]:
            cand = ("fold", body, init, F.list_expr(j, mode))
            try:
                outs = eval_expr(cand, envs, LIB_CTX)
            except Exception:
                continue
            if all(o is not None and tuple(o) == y for o, (_, _, y) in zip(outs, base_rows[:48])):
                return cand
    return None


INVENT_CONVERTER = False
CODEC_ORDER = False
CONVERTERS = {}       # (b_in, b_out) -> module name, invented once and kept


class _ConvTask:
    """self-generated data: the same number written in base b_in (input) and base b_out (output)"""
    def __init__(self, td, b_in, b_out, n=3000, seed=0):
        import random as _r
        r = _r.Random(seed)
        self.task, self.kind, self.k = f"conv{b_in}to{b_out}", td.kind, 1
        rows = []
        for _ in range(n):
            v = r.randrange(0, b_in ** r.randint(1, 7))
            rows.append((["<bos>"] + list(PL2.rep(v, b_in)) + ["="],
                         list(PL2.rep(v, b_out))))
        self.fit_s, self.sel_s = rows[:2500], rows[2500:]
        self.symbols = sorted({t for p, y in rows for t in list(p[1:-1]) + list(y)})
        self.fmt = ext1.module_format([list(p) for p, _ in self.fit_s[:2000]], KIND)


def _faithful_mixed(rows, k, b_in, b_out, p=7):
    tab, conf, tot = {}, 0, 0
    for _, env, y in rows:
        xs = [PL2.parse(s_, b_in) for s_ in (env["X"] if k > 1 else [env["x"]])]
        py = PL2.parse(y, b_out)
        if py is None or None in xs:
            return False
        key = tuple(v % p for v in xs)
        if key in tab:
            tot += 1; conf += tab[key] != py % p
        else:
            tab[key] = py % p
    return tot > 20 and conf <= 0.01 * tot


def _via_converter(td, full_lib, base_rows, t0, left, log):
    ins = {t for _, env, _ in base_rows for s_ in env["X"] for t in s_}
    outs = {t for _, _, y in base_rows for t in y}
    b_in, b_out = _base_of(ins), _base_of(outs | ins if False else outs)
    if b_in == b_out or not _faithful_mixed(base_rows, td.k, b_in, b_out):
        return None
    name = CONVERTERS.get((b_in, b_out))
    if name is False:
        return None
    if name is None:
        ct = _ConvTask(td, b_in, b_out)
        rows = [(p, envp(p, ct.kind, 1), tuple(y)) for p, y in ct.fit_s[:120]]
        body = _exact_fold(ct, full_lib, rows, t0, left, log)
        log(f"  converter {b_in}->{b_out} from self-generated examples: {show(body) if body else None}")
        if body is None:
            CONVERTERS[(b_in, b_out)] = False         # a failed invention is not retried
            return None
        name = ct.task
        if name in full_lib:
            return None
        m = Module(module_from(ct, body), VOC)
        full_lib[name] = m; LIB_CTX[name] = m; CONVERTERS[(b_in, b_out)] = name
        ADMIT[name] = module_id(body, full_lib)
    # re-represent with the converter, then plan in the output base
    codec = name; m = full_lib[codec]
    segs = [list(env["X"]) if td.k > 1 else [env["x"]] for _, env, _ in base_rows]
    flat = m.call_many([(s_,) for ss in segs for s_ in ss])
    if any(o is None for o in flat):
        return None
    rows, i = [], 0
    for (p, env, y), ss in zip(base_rows, segs):
        enc = flat[i:i + len(ss)]; i += len(ss)
        ops = [t for t in p if t in ("+", "*", "-")]
        q = ["<bos>"] + list(enc[0])
        for op, x in zip(ops, enc[1:]):
            q += [op] + list(x)
        rows.append((q + ["="], y))
    view = _View(td, rows)
    e2, _, st = PL2.plan_exact(view, full_lib, envp, b_out, budget=max(0.5, left - (time.process_time() - t0)))
    log(f"  re-represented by invented {codec}: {st.get('status')} {e2 is not None}")
    if e2 is None:
        return None
    cand = _subst(e2, codec)
    envs = [env for _, env, _ in base_rows[:48]]
    outs_ = eval_expr(cand, envs, LIB_CTX)
    if all(o is not None and tuple(o) == y for o, (_, _, y) in zip(outs_, base_rows[:48])):
        return cand
    return None


CONCEPTS = False
SAMPLE_PRIOR = []     # L10 learning-method record: how many examples concept formation needed on earlier problems


def _via_concept(td, full_lib, t0, left, log):
    rows = []
    for p, y in td.fit_s[:3200]:
        env = envp(p, td.kind, 1)
        rows.append((tuple(env["x"]), tuple(y)))
    e = _concept_rows(td, rows, full_lib, t0, left, log, "")
    if e is not None:
        return e
    # goal decomposition: y = A(x).B or B.A(x) with A a known structural value of the input (x, reverse(x));
    # the remainder B over all rows is a new sub-task, on which a concept is formed
    for known, f in ((("x",), lambda x: x), (("call", "reverse", ("x",)), lambda x: x[::-1])):
        for side in ("prefix", "suffix"):
            sub = []
            for x, y in rows:
                a_ = f(x)
                if side == "prefix" and y[:len(a_)] == a_:
                    sub.append((x, y[len(a_):]))
                elif side == "suffix" and len(y) >= len(a_) and y[len(y) - len(a_):] == a_:
                    sub.append((x, y[:len(y) - len(a_)]))
                else:
                    sub = None
                    break
            if not sub:
                continue
            e = _concept_rows(td, sub, full_lib, t0, left, log, f"#{side}")
            if e is not None:
                cand = ("concat", known, e) if side == "prefix" else ("concat", e, known)
                chk = td.fit_s[::max(1, len(td.fit_s) // 200)][:200]
                outs = eval_expr(cand, [envp(p, td.kind, 1) for p, _ in chk], LIB_CTX)
                if all(o is not None and tuple(o) == tuple(y) for o, (_, y) in zip(outs, chk)):
                    log(f"  decomposed: known {side} {show(known)} + formed concept")
                    return cand
    return None


def _concept_rows(td, rows, full_lib, t0, left, log, tag):
    import fsm as FSM
    if not rows or any(len(x) != len(y) for x, y in rows[:50]):
        return None                                    # a Mealy concept emits one symbol per input symbol
    # sample size chosen by the system: start where earlier problems succeeded, double until self-validation passes
    start = sorted(SAMPLE_PRIOR)[len(SAMPLE_PRIOR) // 2] if SAMPLE_PRIOR else 100
    for in_rev in (False, True):
        for out_rev in (False, True):
            n = min(start, len(rows))
            while True:
                if time.process_time() - t0 > left:
                    return None
                pairs = [((x[::-1] if in_rev else x), (y[::-1] if out_rev else y)) for x, y in rows[:n]]
                m, k, trials = FSM.form_concept(pairs)
                if m is not None:
                    name = f"concept_{td.task}{tag}"
                    unit = FSM.FSMModule(name, m)
                    core = ("call", name, ("call", "reverse", ("x",)) if in_rev else ("x",))
                    expr = ("call", "reverse", core) if out_rev else core
                    full_lib[name] = unit; LIB_CTX[name] = unit
                    # independent check on rows it did not learn from (evenly spaced)
                    chk = rows[n::max(1, (len(rows) - n) // 200)][:200] if len(rows) > n else rows[:200]
                    envs = [{"x": x, "X": (x,)} for x, _ in chk]
                    outs = eval_expr(expr, envs, LIB_CTX)
                    if all(o is not None and tuple(o) == tuple(y) for o, (_, y) in zip(outs, chk)):
                        SAMPLE_PRIOR.append(n)
                        ADMIT[name] = "fsm:" + str(abs(hash(str(FSM.to_json(m)))))
                        log(f"  concept formed: {m['n_states']} latent states from {n} examples (view in_rev={in_rev}, "
                            f"out_rev={out_rev}, evidence k={k}, trials {trials})")
                        return expr
                    del full_lib[name]; del LIB_CTX[name]
                if n >= len(rows):
                    break
                n = min(2 * n, len(rows))                 # the last step uses all the data there is
    return None


def module_id(expr_j, lib):
    import hashlib
    callees = sorted(set(_calls(expr_j if isinstance(expr_j, tuple) else expr_j)))
    deps = [ADMIT.get(c, f"base:{c}") for c in callees]
    return hashlib.sha256(json.dumps([repr(expr_j), deps]).encode()).hexdigest()[:16]


def solve_meta(td, full_lib, log, base=0.25, max_total=None):
    max_total = MAX_TOTAL if max_total is None else max_total
    """interleave strategies with doubling budgets; order learned from which strategy solved tasks of this kind"""
    clear_memos(full_lib)
    act = activate(td, full_lib, lambda *a: None)
    order = list(full_lib)[::-1]
    alpha = frozenset(td.symbols)
    exp = EXPERIENCE.get(exp_key(td), {}) if USE_EXPERIENCE else {}
    ev = evidence(td, full_lib, act) if USE_EXPERIENCE else {}
    ranked = sorted([n for n in order if n in act],
                    key=lambda n: (-(ev.get(n, 0) >= 0.5), -exp.get(n, 0), module_alphabet(act[n], VOC) != alpha,
                                   act[n].arity != max(td.k, 1), order.index(n)))
    innate = sorted([n for n in order if n in act and n in BASE_NAMES],
                    key=lambda n: (module_alphabet(act[n], VOC) != alpha, act[n].arity != max(td.k, 1), order.index(n)))
    sexp = STRAT_EXP.get(exp_key(td), {})
    strats = sorted([s for s in STRATEGIES if (s != "plan" or USE_PLAN) and (s != "search" or USE_SEARCH)], key=lambda s: (-sexp.get(s, 0), STRATEGIES.index(s)))
    log(f"  strategy order: {strats} (experience {sexp})")
    t0 = time.process_time()
    b = base
    while time.process_time() - t0 < max_total:
        for st in strats:
            e, acc = _run_strategy(st, td, full_lib, act, ranked, innate, b, log)
            if e is not None:
                log(f"  meta: {st} solved with budget {b:.2f}s")
                return e, acc, time.process_time() - t0, st
        b *= 2
    return None, 0.0, time.process_time() - t0, None


def judge(td, expr, lib, n=200):
    out = {}
    r = random.Random(f"judge:{td.task}")
    for lo, hi in td.ood:
        ex = [td.gen(r, lo, hi) for _ in range(n)]
        o = eval_expr(expr, [envp(tuple(p), td.kind, td.k) for p, _ in ex], lib)
        out[f"{lo}-{hi}"] = sum(v is not None and list(v) == y for v, (_, y) in zip(o, ex)) / n
    return out


def expr_json(e):
    return json.loads(json.dumps(e))


def module_from(td, expr):
    return {"name": td.task, "kind": "expr", "format": td.fmt, "expr": expr_json(expr), "inputs": td.k}


def _calls(e):
    if isinstance(e, tuple):
        if e and e[0] == "call":
            yield e[1]
        for x in e[1:]:
            yield from _calls(x) if isinstance(x, tuple) else ()


if __name__ == "__main__":
    import resource
    import os
    _lim = int(float(os.environ.get("RLIM_GB", "6.5")) * 1e9)
    resource.setrlimit(resource.RLIMIT_AS, (_lim, _lim))   # MemoryError instead of OOM kill
    ap = argparse.ArgumentParser()
    ap.add_argument("--admit", type=int, default=1)
    ap.add_argument("--order", type=int, default=0)
    ap.add_argument("--tasks", default=",".join(TASKS))
    ap.add_argument("--contracts", type=int, default=1)
    ap.add_argument("--top", type=int, default=6)
    ap.add_argument("--preload", default="")
    ap.add_argument("--schemas", type=int, default=0)
    ap.add_argument("--roles", type=int, default=0)
    ap.add_argument("--meta", type=int, default=0)
    ap.add_argument("--max_total", type=float, default=2400.0)
    ap.add_argument("--plan", type=int, default=0)
    ap.add_argument("--search", type=int, default=1)
    ap.add_argument("--lean", type=float, default=0.0)
    ap.add_argument("--lean2", type=float, default=0.0)
    ap.add_argument("--fastload", type=int, default=0)
    ap.add_argument("--act", type=int, default=1)
    ap.add_argument("--indep", default="")
    ap.add_argument("--lean3", type=float, default=0.0)
    ap.add_argument("--modulus", type=int, default=1001)
    ap.add_argument("--primes", default="")
    ap.add_argument("--depth", type=int, default=1)
    ap.add_argument("--rep", type=int, default=0)
    ap.add_argument("--unbiased", type=int, default=0)
    ap.add_argument("--convert", type=int, default=0)
    ap.add_argument("--nfit", type=int, default=0)
    ap.add_argument("--concepts", type=int, default=0)
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    lines = []
    def log(s):
        print(s, flush=True); lines.append(s)
    voc = None
    t0 = time.process_time()
    # run with judging inline
    voc = setup()
    VOC = voc
    USE_EXPERIENCE = bool(a.admit)                       # control: no learning of any kind
    lib = load_modules(voc, ["add", "mul1", "copy", "reverse"])
    add2 = json.loads((OUT / "checks" / "add2_module.json").read_text())
    lib["binary_addition"] = Module(add2, voc); LIB_CTX["binary_addition"] = lib["binary_addition"]
    TOP_SIZE = a.top
    USE_META = bool(a.meta)
    USE_PLAN = bool(a.plan)
    USE_SEARCH = bool(a.search)
    LEAN_BUDGET = a.lean or a.lean2 or a.lean3 or LEAN_BUDGET
    TASK_BUDGET = a.lean3
    PL2.M = a.modulus
    PL2.PROBE_ABOVE_M = a.modulus != 1001
    PL2.MODS = tuple(int(v) for v in a.primes.split(",")) if a.primes else None
    PL2.REC_DEPTH = a.depth
    PL2.SEQ_PROVEN_EXIT = bool(a.rep)
    PL2.UNBIASED_VERIFY = bool(a.unbiased)
    INVENT_CONVERTER = bool(a.convert)
    CODEC_ORDER = bool(a.convert)
    CONCEPTS = bool(a.concepts)
    USE_ACT = bool(a.act)
    MAX_TOTAL = a.max_total
    if a.contracts:
        apply_contracts(lib, voc, log)
    if a.preload:                                        # lifelong memory: programs + experience from an earlier run
        prev = {"solved": {}}
        for pf in a.preload.split(","):
            for pn, ps in json.load(open(pf))["solved"].items():
                prev["solved"].setdefault(pn, ps)
        def tup(x):
            return tuple(tup(v) for v in x) if isinstance(x, list) else x
        for pn, ps in sorted(prev["solved"].items(), key=lambda kv: kv[1]["round"]):
            ptd = ChainTask(pn, n_fit=300, n_sel=10) if a.fastload else ChainTask(pn); pe = tup(ps["expr_json"])
            pm = Module(module_from(ptd, pe), voc); pm._task_alpha = tuple(ptd.symbols); lib[pn] = pm; LIB_CTX[pn] = pm
            hw = {"top": "search", "fold": "search", "schema": "schema", "role": "role", "plan": "plan"}.get(ps.get("how"))
            if hw:
                sx = STRAT_EXP.setdefault(exp_key(ptd), {})
                sx[hw] = sx.get(hw, 0) + 1
            pex = EXPERIENCE.setdefault(exp_key(ptd), {})
            for c in ps["calls"]:
                pex[c] = pex.get(c, 0) + 1
        log(f"preloaded {len(prev['solved'])} programs from {a.preload}")
        if a.schemas:
            USE_SCHEMAS = True
            mine_schemas([(pn, tup(ps["expr_json"])) for pn, ps in prev["solved"].items()])
            log(f"mined {len(SCHEMAS)} schemas")
        if a.roles:
            USE_ROLES = True
            seen_r = set()
            for pn, ps in prev["solved"].items():
                sk, nh = role_abstract(tup(ps["expr_json"]))
                if nh == 0 or repr(sk) in seen_r:
                    continue
                seen_r.add(repr(sk)); ROLE_SCHEMAS.append((sk, nh, pn, family(pn)))
            log(f"mined {len(ROLE_SCHEMAS)} role schemas")
    if a.indep:                                          # commit-reveal independent tasks
        import indep
        itasks, idesc = (indep.make_rep(a.indep[4:]) if a.indep.startswith("rep:") else
                         indep.make_fsm(a.indep[4:]) if a.indep.startswith("fsm:") else indep.make(a.indep))
        TASKS.update(itasks)
        a.tasks = ",".join(itasks)
        log(f"independent tasks from seed {a.indep}: " + ", ".join(f"{n}={d}" for n, d in idesc.items()))
    names = a.tasks.split(","); random.Random(a.order).shuffle(names)
    tds = {n: (ChainTask(n, n_fit=a.nfit, n_sel=50) if a.nfit else ChainTask(n)) for n in names}   # --nfit: data the solver asks for
    exprs, solved, rounds = {}, {}, 0
    while True:
        rounds += 1; new = 0
        for n in names:
            if n in solved:
                continue
            log(f"[round {rounds}] {n} (library {len(lib)})")
            tl0 = time.process_time()
            try:
                e, acc, cpu, how = (solve_lean7 if a.lean3 and a.rep else solve_lean3 if a.lean3 else solve_lean2 if a.lean2 else solve_lean if a.lean else solve_meta if USE_META else solve)(tds[n], lib, log)
            except MemoryError:
                clear_memos(lib); import gc; gc.collect()
                e, acc, cpu, how = None, 0.0, -1.0, "memory"
                log("  memory limit reached")
            TASK_CPU[n] = TASK_CPU.get(n, 0.0) + (time.process_time() - tl0)     # uniform: whole solve call
            if e is None:
                log(f"  unsolved ({cpu:.1f}s)"); continue
            exprs[n] = e
            solved[n] = {"expr": show(e), "size": size(e), "select": acc, "cpu": round(cpu, 4), "round": rounds,
                         "how": how, "calls": sorted(set(_calls(e))), "expr_json": expr_json(e),
                         "cpu_loop": round(TASK_CPU[n], 4)}
            new += 1
            if a.admit and USE_META and how in STRATEGIES:
                sx = STRAT_EXP.setdefault(exp_key(tds[n]), {})
                sx[how] = sx.get(how, 0) + 1
            callees = set(_calls(e))
            if a.admit and (n in lib or n in callees or not callees <= set(lib)):
                log(f"  NOT ADMITTED: name exists, self-reference or unknown callee ({n})")   # N05/N06
            elif a.admit:
                ADMIT[n] = module_id(e, lib)
                solved[n]["module_id"] = ADMIT[n]
                solved[n]["evidence"] = {"status": "OBSERVED", "verified_examples": 48 if a.lean3 or a.lean2 else len(tds[n].sel_s),
                                         "ood_judged_before_admission": False, "depends_on": sorted(callees)}
                m = Module(module_from(tds[n], e), voc); lib[n] = m; LIB_CTX[n] = m
                m._task_alpha = tuple(tds[n].symbols)
                ex = EXPERIENCE.setdefault(exp_key(tds[n]), {})
                for c in solved[n]["calls"]:
                    ex[c] = ex.get(c, 0) + 1
            log(f"  SOLVED round {rounds} cpu {cpu:.1f}s calls {solved[n]['calls']}")
            json.dump({"partial": True, "solved": solved}, open(f"results/CHAIN/partial_admit{a.admit}_order{a.order}{a.tag}.json", "w"), indent=1)
        if a.lean3 and new == 0 and not FALLBACK and len(solved) < len(names):
            FALLBACK = True                               # one more sweep without OBSERVED pruning
            log("[fallback sweep: OBSERVED pruning off]")
            continue
        if new == 0 or not a.admit:
            break
    for n in solved:
        solved[n]["judge"] = judge(tds[n], exprs[n], lib)
        log(f"judge {n}: {solved[n]['judge']}")
    res = {"admit": a.admit, "order": a.order, "order_names": names, "rounds": rounds, "solved": solved,
           "unsolved": [n for n in names if n not in solved], "cpu_total": round(time.process_time() - t0, 1),
           "task_cpu": {n: round(v, 4) for n, v in TASK_CPU.items()}, "task_cpu_sum": round(sum(TASK_CPU.values()), 4),
           "tasks_desc": (idesc if a.indep else {}),
           "concept_units": {n_: m_.spec for n_, m_ in LIB_CTX.items() if getattr(m_, "kind", "") == "fsm"}}
    tag = f"chain_admit{a.admit}_order{a.order}_n{len(names)}_top{a.top}_contract{a.contracts}" + (f"_{a.tag}" if a.tag else "")
    json.dump(res, open(f"results/CHAIN/{tag}.json", "w"), indent=1)
    open(f"results/CHAIN/{tag}.log", "w").write("\n".join(lines))
    print(json.dumps({k: v for k, v in res.items() if k != "solved"}), flush=True)
