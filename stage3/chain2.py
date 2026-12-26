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
import wclock
import wclock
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
KIND.update({t: "op" for t in ("-", "(", ")", "x", "<eq_in>", "<pop>", "<push0>", "<push1>")})   # external suite tokens
KIND.update({t: "other" for t in ("<missing>", "<empty>")})


class ChainTask:
    """duck-types ext1.TaskData for fold_decomp"""
    def __init__(self, name, seed=0, n_fit=30000, n_sel=2000):
        gen, fit_r, sel_r, self.ood = TASKS[name]
        r = random.Random(f"{name}:{seed}")
        self.task, self.gen, self.kind = name, gen, KIND
        self.fit_s = [tuple(map(tuple, gen(r, *fit_r))) for _ in range(n_fit)]
        self.sel_s = [tuple(map(tuple, gen(r, *sel_r))) for _ in range(n_sel)]
        from collections import Counter
        self.k = max(1, Counter(len(segments(p[1:-1], KIND)) for p, _ in self.fit_s[:2000]).most_common(1)[0][0])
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
            wclock.tick("call_row", len(arg_list))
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
                        ADMIT[name] = "fsm:" + str(_stable_id(str(FSM.to_json(m))))
                        log(f"  concept formed: {m['n_states']} latent states from {n} examples (view in_rev={in_rev}, "
                            f"out_rev={out_rev}, evidence k={k}, trials {trials})")
                        return expr
                    del full_lib[name]; del LIB_CTX[name]
                if n >= len(rows):
                    break
                n = min(2 * n, len(rows))                 # the last step uses all the data there is
    return None


# ------------------------------------------------------------------ DISC (2026-12-04): discovery strategies as data
# One generic search over discovery strategies replaces the hand-written views and decompositions of L7-L10
# (codec loop, reversed output, known prefix/suffix + concept). A strategy is a sequence of generic transforms of the
# examples, then an inducer:
#   IN(c)     every input segment re-encoded by a unary library module c        lift: x -> c(x)
#   OUT(c)    output re-encoded by c, admitted only if c(c(y)) = y on the data    lift: c(e)
#   PRE(c,j)  every output starts with c(X_j); the rest is the new goal           lift: concat(c(X_j), e)
#   SUF(c,j)  every output ends with c(X_j)                                       lift: concat(e, c(X_j))
#   inducers  PLAN (exact residue + structural planner), STATE (state merging), FOLD (exact fold)
# The engine never reads a domain name. Without learning (OFF) strategies are tried in a fixed generic order
# (depth, kind, name) with iterative deepening and doubling time slices; views equal on the data are merged
# (observational equivalence). With learning (ON) every solved task leaves a record (pure data: transforms, inducer,
# CPU); later tasks first try the recorded strategies, ranked by how often their template (modules admitted during the
# run abstracted to '?') and their template without the inducer worked, with a time slice learned from the records.
DISC = False
DISC_LEARN = False
DISC_TRACE = bool(int(__import__('os').environ.get('DISC_TRACE', '0')))
DISC_DEPTH = 3
DISC_S0 = 0.25          # first time slice per (strategy, inducer); x4 per round
DISC_NV = 1000          # examples carried by a view
DISC_CAP = 400          # views kept per depth (reaching it is recorded as a cause of UNKNOWN)
DISC_MEM = []           # strategy records
DISC_DOMAIN = ""        # provenance label only (written into records, never read by the search)
DISC_ROUND = 1
TASK_LIFE = {}          # per-task CPU over the whole run (budget resets do not touch it)
SOUND = False           # 2026-12-05 execution contracts (contracts_test.py) on
KNOW_VER = [0]          # bumps whenever the library, the methods or the rules change (contract C16)
DELTA = False           # 2026-12-06: after a knowledge change search only what became possible
LIB_VER = [0]           # bumps only when a library module is added (what PLAN and FOLD search over)
DELTA_BUDGET = 5.0      # a new rule gives an unsolved problem this much more time (not a reset)


_ID_SEEN = {}


def _stable_id(obj):
    """a content identifier, the same in every process. CRC32 collided (review 2026-12-07: two different call
    structures, same value at the 89,823rd candidate), so: 64 bits of SHA-256, and the content behind every
    identifier is remembered - a second content with the same identifier is an error, not a silent merge."""
    import hashlib
    r = repr(obj)
    v = int.from_bytes(hashlib.sha256(r.encode()).digest()[:8], "big")
    prev = _ID_SEEN.setdefault(v, r)
    if prev != r:
        raise RuntimeError(f"identifier collision: {prev[:80]} / {r[:80]}")
    return v


C16C_MODE = 1           # 1: number of one-argument modules (frozen 7ca8662); 2: their identities (2026-12-06, review:
                        # the same count with a replaced module is a different view); 0: off (control)
DEFER_KEEP = False      # 2026-12-06: a deferred problem keeps getting rounds until its budget is used
_SERIAL = {}            # id(module) -> (module, serial): holding the module keeps its id from being reused


def _serial(m):
    e = _SERIAL.get(id(m))
    if e is None or e[0] is not m:
        e = _SERIAL[id(m)] = (m, len(_SERIAL) + 1)
    return e[1]


def _lib_sig(mods):
    """the identity of a set of modules: same names bound to the same objects (a replaced module changes it)"""
    return hash(frozenset((n, _serial(m)) for n, m in mods.items()))


def _attempt_key(ts, ind):
    """what an attempt's outcome depends on. STATE reads only the view's data; a certificate or an inapplicable
    transform is a fact about the data; so those are never retried. PLAN and FOLD also search the library, so their
    outcome can change when a module is added. New methods and rules make new transform sequences, i.e. new keys."""
    if SOUND and DELTA:
        key = (ts, ind)
        if ind in ("PLAN", "FOLD"):
            key += ((_lib_sig(LIB_CTX),) if C16C_MODE == 2 else (LIB_VER[0],))   # the learner searches the library
        if C16C_MODE and any(t[0] == "UNDO" for t in ts):
            un = _unary(LIB_CTX)
            key += ((_lib_sig({n: LIB_CTX[n] for n in un}),) if C16C_MODE == 2 else (len(un),))   # the view itself: UNDO looks for an inverse among all
        return key                                       # one-argument modules (contract C16c)
    if SOUND:
        return (ts, ind, KNOW_VER[0])
    return (ts, ind)
DISC_COST = {}          # (template, inducer) -> (proposal tries, CPU they took)
DISC_STATS = {}         # (signature or '*', template, inducer) -> (successes, tries, CPU): what the ranking learns
DISC_STATUS = {}        # task -> metacognitive verdict (SOLVED / IMPOSSIBLE / UNKNOWN + cause)
DISC_BASE = set()       # library names at start (kept by name in templates)
INDUCERS = ("PLAN", "STATE", "FOLD")


class _SliceOver(BaseException):          # not an Exception: inducers' broad excepts cannot swallow it
    pass


_ARMED = [False]


_WATCH = [False]
WATCHDOG = []           # (task context) every time the real-CPU watchdog ended a slice in deterministic mode


def _on_prof(signum, frame):
    if _ARMED[0]:
        _ARMED[0] = False
        if _WATCH[0]:
            WATCHDOG.append(round(wclock.V[0], 3))
        raise _SliceOver()


def _run_sliced(fn, slice_, *args):
    """hard CPU limit for one call (process CPU timer): an inducer cannot overrun its slice (audit V15). A signal that
    lands after the call has returned is absorbed (the result is then reported as BUDGET, never as a crash)"""
    import signal
    old = signal.signal(signal.SIGPROF, _on_prof)
    out = (None, "BUDGET")
    try:
        try:
            _ARMED[0] = True
            if wclock.ON[0]:                             # deterministic: the slice ends at a counted point
                wclock.arm(max(0.01, slice_ + 0.05), _SliceOver)
                _WATCH[0] = True                         # safety net for work nobody counts: a real-CPU watchdog at
                signal.setitimer(signal.ITIMER_PROF, 10 * max(0.01, slice_ + 0.05) + 5.0)   # 10x the slice; if it
            else:                                        # fires, the run is no longer deterministic (counted, reported)
                signal.setitimer(signal.ITIMER_PROF, max(0.01, slice_ + 0.05))
            out = fn(*args)
        finally:
            _ARMED[0] = False
            _WATCH[0] = False
            wclock.disarm()
            signal.setitimer(signal.ITIMER_PROF, 0)
    except _SliceOver:
        _ARMED[0] = False
        wclock.disarm()
        signal.setitimer(signal.ITIMER_PROF, 0)
        out = (None, "BUDGET")
    signal.signal(signal.SIGPROF, old)
    return out


def _mod_many(lib, c, seqs):
    if c == "id":
        return [tuple(s) for s in seqs]
    try:
        out = lib[c].call_many([(tuple(s),) for s in seqs])
    except Exception:
        return None
    if any(o is None for o in out):
        return None
    return [tuple(o) for o in out]


def _tf_apply(t, rows, lib):
    kind = t[0]
    wclock.tick("probe_row", len(rows))
    if kind == "FLAT":                                   # repair: the input as written, one sequence
        if all(len(segs) == 1 for segs, _, _ in rows):
            return None
        new = []
        for segs, ops, y in rows:
            if len(ops) != len(segs) - 1:
                return None
            body = list(segs[0])
            for op, s_ in zip(ops, segs[1:]):
                body += [op] + list(s_)
            new.append(((tuple(body),), (), y))
        return new
    if kind == "LASTOF":                                 # repair: the answer is the last output of a sequence whose
        if any(len(segs) != 1 or len(y) != 1 for segs, _, y in rows):   # earlier outputs are the answers to the
            return None                                  # examples that are prefixes of this one (unknown: None)
        if any(len(segs[0]) == 0 for segs, _, _ in rows):
            return None                                  # contract C05: last() of an empty sequence is undefined
        lab = {segs[0]: y[0] for segs, _, y in rows}
        new = []
        for segs, ops, y in rows:
            x = segs[0]
            z = tuple(lab.get(x[:i + 1]) for i in range(len(x) - 1)) + (y[0],)
            new.append((segs, ops, z))
        return new
    if kind in ("PREX", "SUFX"):                         # invented: a known part of the output, as found in a solution
        envs = [{"X": tuple(segs), "x": segs[0]} for segs, _, _ in rows]
        try:
            known = eval_expr(t[1], envs, LIB_CTX)
        except Exception:
            return None
        if any(a is None for a in known) or all(len(a) == 0 for a in known):
            return None
        new = []
        for (segs, ops, y), a in zip(rows, known):
            a = tuple(a)
            if kind == "PREX":
                if y[:len(a)] != a:
                    return None
                new.append((segs, ops, y[len(a):]))
            else:
                if len(y) < len(a) or y[len(y) - len(a):] != a:
                    return None
                new.append((segs, ops, y[:len(y) - len(a)]))
        return new
    if kind == "UNDO":                                   # invented: an operation found outermost in a solution;
        ys = [y for _, _, y in rows]                     # undo it with any library module d such that c(d(y)) = y
        for d in [t[1]] + [u for u in _unary(lib) if u != t[1]]:
            o3 = _mod_many(lib, d, ys[:3])                  # three rows first: most modules fail at once
            if o3 is None or o3 == ys[:3] or _mod_many(lib, t[1], o3) != ys[:3]:
                continue
            out = _mod_many(lib, d, ys)
            if out is None or out == ys:
                continue
            back = _mod_many(lib, t[1], out)
            if back is not None and back == ys:
                return [(segs, ops, o) for (segs, ops, _), o in zip(rows, out)]
        return None
    if kind == "IN":
        flat = [s for segs, _, _ in rows for s in segs]
        out = _mod_many(lib, t[1], flat)
        if out is None:
            return None
        new, i = [], 0
        for segs, ops, y in rows:
            new.append((tuple(out[i:i + len(segs)]), ops, y)); i += len(segs)
        return new
    if kind == "OUT":
        ys = [y for _, _, y in rows]
        out = _mod_many(lib, t[1], ys)
        if out is None or out == ys:
            return None
        back = _mod_many(lib, t[1], out)
        if back is None or back != ys:
            return None                                # not invertible on the data: the lift would be wrong
        return [(segs, ops, o) for (segs, ops, _), o in zip(rows, out)]
    c, j = t[1], t[2]
    known = _mod_many(lib, c, [segs[j] for segs, _, _ in rows])
    if known is None or all(len(a) == 0 for a in known):
        return None
    new = []
    for (segs, ops, y), a in zip(rows, known):
        if kind == "PRE":
            if y[:len(a)] != a:
                return None
            new.append((segs, ops, y[len(a):]))
        else:
            if len(y) < len(a) or y[len(y) - len(a):] != a:
                return None
            new.append((segs, ops, y[:len(y) - len(a)]))
    return new


def _subst_body(e):
    if isinstance(e, tuple) and e and e[0] in ("x", "X"):
        return ("x",)
    if isinstance(e, tuple):
        return tuple(_subst_body(v) if isinstance(v, tuple) else v for v in e)
    return e


def _lift(t, e):
    kind = t[0]
    if kind == "FLAT":
        return _subst_body(e) if e is not None else None
    if kind == "LASTOF":
        return ("call", "last", e) if e is not None else None
    if kind in ("PREX", "SUFX"):
        if e is None:
            return t[1]
        return ("concat", t[1], e) if kind == "PREX" else ("concat", e, t[1])
    if kind == "UNDO":
        return ("call", t[1], e) if e is not None else None
    if kind == "IN":
        return _subst(e, t[1]) if e is not None else None
    if kind == "OUT":
        return ("call", t[1], e) if e is not None else None
    known = ("X", t[2]) if t[1] == "id" else ("call", t[1], ("X", t[2]))
    if e is None:
        return known
    return ("concat", known, e) if kind == "PRE" else ("concat", e, known)


def _lift_all(ts, e):
    for t in reversed(ts):
        e = _lift(t, e)
    return e


def _sig(rows, n=60):
    return hash(tuple((segs, ops, y) for segs, ops, y in rows[:n]))     # operators included (contract C01)


def _same_view(a, b):
    """two views are interchangeable for every learner only if they are equal on every row (contract C02)"""
    return a is not None and b is not None and len(a) == len(b) and all(r1 == r2 for r1, r2 in zip(a, b))


class _RowView:
    """a strategy's view of the task as a task object the inducers accept"""
    def __init__(self, td, rows, tag):
        fit = []
        for segs, ops, y in rows:
            q = ["<bos>"] + list(segs[0])
            for op, s_ in zip(ops, segs[1:]):
                q += [op] + list(s_)
            fit.append((tuple(q + ["="]), tuple(y)))
        self.task, self.kind, self.k, self.fmt = td.task + "#" + tag, td.kind, td.k, td.fmt
        self.fit_s, self.sel_s = fit, fit[:50]
        self.symbols = sorted({t for p, y in fit[:2000] for t in list(p) + list(y)} - {"<bos>", "=", "+", "*", "-"})


def _ind_plan(td, rows, lib, budget, rnd, log, tag):
    view = _RowView(td, rows, tag)
    if not view.symbols or any(not t.isdigit() for t in view.symbols):
        return None, "EXHAUSTED"
    b = _base_of(view.symbols)
    t0 = time.process_time()
    e, _, st = PL2.plan_exact(view, lib, envp, b, budget=budget, prune=rnd < 2)
    if e is None and st.get("faithful") is False:
        rest = budget - (time.process_time() - t0)
        if rest > 0:
            e, _, st = PL2.plan_seq(view, lib, envp, budget=rest, prune=rnd < 2)
    if e is not None:
        return e, "SOLVED"
    s_ = st.get("status", "")
    return None, ("BUDGET" if "budget" in s_ or "memory" in s_ else "EXHAUSTED")


CAUSAL = False


def _causal(pairs):
    """a necessary condition for any Mealy machine (2026-12-06, AKD): from a fixed start state the machine emits
    y_t = lam(delta*(q0, x_1..x_t), x_t), a function of the input prefix x_1..x_t. So two rows with the same prefix
    x_1..x_t and different known y_t admit no machine at all. One pass over a trie of input prefixes."""
    root = {}
    for x, y in pairs:
        node = root
        for xt, yt in zip(x, y):
            nxt = node.get(xt)
            if nxt is None:
                nxt = node[xt] = [{}, None]
            if yt is not None:
                if nxt[1] is None:
                    nxt[1] = yt
                elif nxt[1] != yt:
                    return False
            node = nxt[0]
    return True


def _ind_state(td, rows, lib, budget, rnd, log, tag):
    import fsm as FSM
    if any(len(segs) != 1 for segs, _, _ in rows):
        return None, "CERT:arity"
    pairs_all = [(segs[0], y) for segs, _, y in rows]
    partial = any(o is None for _, y in pairs_all for o in y)
    if any(len(x) != len(y) for x, y in pairs_all):
        return None, "CERT:mealy-length"              # a Mealy machine emits exactly one symbol per input symbol
    if CAUSAL and not _causal(pairs_all):
        return None, "CERT:non-causal"                # y_t depends on input after position t (proof in _causal)
    t0 = time.process_time()
    start = sorted(SAMPLE_PRIOR)[len(SAMPLE_PRIOR) // 2] if (SAMPLE_PRIOR and DISC_LEARN) else 100
    n = min(start, len(pairs_all))
    while True:
        if time.process_time() - t0 > budget:
            return None, "BUDGET"
        m, k, trials = (FSM.form_concept_partial if partial else FSM.form_concept)(pairs_all[:n])
        if m is not None:
            name = f"concept_{td.task}#{tag}"
            unit = FSM.FSMModule(name, m)
            chk = pairs_all[n::max(1, (len(pairs_all) - n) // 200)][:200] if len(pairs_all) > n else pairs_all[:200]
            if all(FSM.agrees(m, x, y) for x, y in chk):
                if DISC_LEARN:
                    SAMPLE_PRIOR.append(n)
                return ("unit", name, unit), "SOLVED"
        if n >= len(pairs_all):
            return None, "EXHAUSTED"
        n = min(2 * n, len(pairs_all))


def _ind_fold(td, rows, lib, budget, rnd, log, tag):
    view = _RowView(td, rows, tag)
    if not view.symbols or any(not t.isdigit() for t in view.symbols):
        return None, "EXHAUSTED"
    base_rows = [(p, envp(p, view.kind, view.k), y) for p, y in view.fit_s[:120]]
    if any(len(env["X"]) != view.k for _, env, _ in base_rows):
        return None, "EXHAUSTED"
    t0 = time.process_time()
    e = _exact_fold(view, lib, base_rows, t0, budget, lambda *a: None)
    if e is not None:
        return e, "SOLVED"
    return None, ("BUDGET" if time.process_time() - t0 > budget else "EXHAUSTED")


IND_FN = {"PLAN": _ind_plan, "STATE": _ind_state, "FOLD": _ind_fold}


def _signature(td, raw):
    """shape of the data, read from the examples only: arity, length relation of output to input, alphabet relation"""
    xl = [sum(len(s_) for s_ in segs) for segs, _, _ in raw[:300]]
    yl = [len(y) for _, _, y in raw[:300]]
    if all(a == b for a, b in zip(xl, yl)):
        lr = "eq"
    elif xl and xl[0] and yl[0] % xl[0] == 0 and all(b == (yl[0] // xl[0]) * a for a, b in zip(xl, yl)):
        lr = f"x{yl[0] // xl[0]}"
    else:
        lr = "other"
    ain = {t for segs, _, _ in raw[:300] for s_ in segs for t in s_}
    aout = {t for _, _, y in raw[:300] for t in y}
    return (td.k, lr, aout <= ain)


def _abstract(ts):
    return tuple(t if t[0] in ("PREX", "SUFX", "UNDO", "FLAT", "LASTOF") else
                 (t[0], t[1] if t[1] in DISC_BASE or t[1] == "id" else "?") + tuple(t[2:]) for t in ts)


# ------------------------------------------------------------------ INV (2026-12-05): methods invented from solutions
# No transform kind is given. After every solution the engine reads its own program and turns every way of splitting
# it into "known context + rest" into a method for later problems (goal regression over its own solutions):
#   concat(K, R) with K computed from the input alone   -> PREX(K): an output that starts with K(x): solve the rest
#   concat(R, K)                                        -> SUFX(K)
#   c(R) with c a one-argument module                   -> UNDO(c): undo c with any module d with c(d(y)) = y
#   c(X_j) with c a one-argument module                 -> IN(c): read the input through c
# Given by a person: this one splitting rule and the inverse of concat (cut a known prefix or suffix). Not given: which
# methods exist; they come only from programs the engine itself found.
INV = False
METHODS = {}            # invented method -> {"from": [domains], "tasks": [tasks]}
REPAIR = False
STRUCT = False          # escalation after failure: synthesise an execution structure from generic parts (struct_synth.py)
STRUCT_MEM_ON = True    # reuse structures found before (memory) before synthesising
STRUCT_BUDGET = 15.0
STRUCT_MEM = []         # [{"program", "law", "order", "task", "dom"}]
RULE_EPOCH = [0]        # count of rules made; a problem left unsolved before a new rule gets one fresh budget
INDUCER_PROPS = {}      # inducer -> property -> [held, violated]: what the engine observed about its own solutions
FAIL_CERTS = {}         # inducer certificate -> count: why inducers refused problems
# repair rules (2026-12-05): a refused precondition of an inducer, whose observed properties make the refusal
# repairable, becomes a new method. Given by a person: the three properties checked on solutions, and for each refusal
# the property it needs and the data change that meets it. Not given: whether the properties hold (the engine checks
# its own solutions), when a rule is made (only after it has seen the refusal), and where rules are used.
REPAIRS = {"CERT:arity": (("FLAT",), ("one_seq",)), "CERT:mealy-length": (("LASTOF",), ("len_eq", "prefix_closed"))}


class _LastModule:
    """the selector of the LASTOF repair: the last symbol of a sequence"""
    def __init__(self):
        self.name, self.arity, self.kind, self.memo = "last", 1, "prim", {}
        self.spec = {"name": "last", "kind": "prim", "rule": "LASTOF"}

    def call_many(self, args):
        return [(tuple(a[0])[-1],) if a[0] is not None and len(a[0]) else None for a in args]


def _observe_state(rows):
    """properties of a state-inducer solution, read from its data"""
    pr = INDUCER_PROPS.setdefault("STATE", {})
    one = all(len(segs) == 1 for segs, _, _ in rows)
    eq = one and all(len(segs[0]) == len(y) for segs, _, y in rows)
    res = {"one_seq": one, "len_eq": eq}
    if one:
        lab = {segs[0]: y for segs, _, y in rows}
        checked, bad = 0, 0
        for segs, _, y in rows:
            x = segs[0]
            for i in range(1, len(x)):
                if x[:i] in lab:
                    pairs_ = [(a, b) for a, b in zip(lab[x[:i]], y[:i]) if a is not None and b is not None]
                    if pairs_:                           # contract C19: only comparisons with both labels known
                        checked += 1
                        if any(a != b for a, b in pairs_):
                            bad += 1
        if checked:
            res["prefix_closed"] = bad == 0
    for p, v in res.items():
        h = pr.setdefault(p, [0, 0])
        h[0 if v else 1] += 1


REPAIR_FROM_START = False   # control: rules allowed without any observation


def _learned(prop):
    if REPAIR_FROM_START:
        return True
    h = INDUCER_PROPS.get("STATE", {}).get(prop, [0, 0])
    return h[0] >= 3 and h[1] == 0


def _make_repairs(certs, dom, lib, log):
    new = []
    for cert in certs:
        if cert not in REPAIRS:
            continue
        meth, props = REPAIRS[cert]
        if meth in METHODS or not all(_learned(p) for p in props):
            continue
        METHODS[meth] = {"from": [dom], "tasks": [],
                         "rule": f"repair of {cert}: state-inducer solutions so far all had " +
                                 ", ".join(f"{p} ({INDUCER_PROPS.get('STATE', {}).get(p, [0])[0]} solutions)" for p in props)}
        if meth == ("LASTOF",) and "last" not in lib:
            lib["last"] = _LastModule(); LIB_CTX["last"] = lib["last"]
            LIB_VER[0] += 1
        log(f"  new rule {meth[0]}: {METHODS[meth]['rule']}")
        RULE_EPOCH[0] += 1
        KNOW_VER[0] += 1
        new.append(meth)
    return new            # method -> {"from": [domains], "tasks": [tasks]}


def _xonly(e):
    if not isinstance(e, tuple) or not e:
        return True
    if e[0] in ("acc", "e", "fold", "map"):
        return False
    return all(_xonly(v) for v in e[1:] if isinstance(v, tuple))


def _norm_x(e):
    if isinstance(e, tuple) and e == ("x",):
        return ("X", 0)
    if isinstance(e, tuple):
        return tuple(_norm_x(v) if isinstance(v, tuple) else v for v in e)
    return e


def extract_methods(expr, lib):
    out = set()

    def walk(e):
        if not isinstance(e, tuple) or not e:
            return
        if e[0] == "concat" and len(e) == 3:
            if _xonly(e[1]):
                out.add(("PREX", e[1]))
            if _xonly(e[2]):
                out.add(("SUFX", e[2]))
        if e[0] == "call" and len(e) == 3 and getattr(lib.get(e[1]), "arity", 0) == 1:
            out.add(("UNDO", e[1]))
            if isinstance(e[2], tuple) and e[2][0] == "X" and e[1] != "copy":
                out.add(("IN", e[1]))
        for v in e[1:]:
            if isinstance(v, tuple):
                walk(v)
    walk(_norm_x(expr))
    return out


def _show_safe(e):
    if not isinstance(e, tuple):
        return e
    try:
        return show(e)
    except Exception:
        return repr(e)


def generalize_methods(dom):
    """anti-unification over invented methods: two methods of one kind that differ only in the module become a method
    with a hole ('?') for any one-argument module"""
    new = []
    for kind in ("IN", "UNDO"):
        mods = sorted({m[1] for m in METHODS if m[0] == kind and m[1] != "?"})
        if len(mods) >= 2 and (kind, "?") not in METHODS:
            new.append(((kind, "?"), mods))
    for kind in ("PREX", "SUFX"):
        by_j = {}
        for m in METHODS:
            if m[0] == kind and m[1][0] == "call" and len(m[1]) == 3 and m[1][2][0] == "X" and m[1][1] != "?":
                by_j.setdefault(m[1][2], set()).add(m[1][1])
        for xj, mods in by_j.items():
            key = (kind, ("call", "?", xj))
            if len(mods) >= 2 and key not in METHODS:
                new.append((key, sorted(mods)))
    for key, mods in new:
        METHODS[key] = {"from": [dom], "tasks": [], "abstracted_from": mods[:12]}
    return [k for k, _ in new]


def _max_x(e):
    if not isinstance(e, tuple) or not e:
        return -1
    if e[0] == "X":
        return e[1]
    return max([_max_x(v) for v in e[1:] if isinstance(v, tuple)] + [-1])


def _unary(lib):
    return sorted(c for c, m in lib.items() if getattr(m, "arity", 0) == 1 and not c.startswith("concept_"))


def _children(td, rows60, lib, ts, tier=1):
    """generic transforms applicable to a view, in a fixed order (kind, module name, segment)"""
    if INV:                                              # only methods the engine invented, in order of invention;
        un = _unary(lib)                                 # an abstracted method ('?') stands for every unary module;
        out, gen = [], []                                # specific methods first, then the abstracted ones
        # specific methods ordered by how many of the engine's own solutions contain them (then invention order)
        for m in sorted(METHODS, key=lambda m_: (len(m_) > 1, -len(METHODS[m_]["tasks"]))):   # repair rules first
            if len(m) == 1:
                out.append(m)
            elif m[0] in ("UNDO", "IN"):
                if m[1] == "?":
                    gen += [(m[0], c) for c in un if c != "copy"]
                elif m[1] in lib:
                    out.append(m)
            elif m[1][0] == "call" and m[1][1] == "?":
                if m[1][2][1] < td.k:
                    gen += [(m[0], ("call", c, m[1][2])) for c in un if c != "copy"]
            elif _max_x(m[1]) < td.k:
                out.append(m)
        return list(dict.fromkeys(out + (gen if tier else [])))
    un = _unary(lib)
    out = []
    for kind in ("PRE", "SUF", "OUT", "IN"):
        if kind in ("PRE", "SUF"):
            for j in range(td.k):
                for c in ["id"] + un:
                    out.append((kind, c, j))
        else:
            for c in un:
                if c == "copy":
                    continue
                out.append((kind, c))
    return out


HOLDOUT = False


def _exact_on(cand, rows, envs):
    try:
        outs = _run_sliced(lambda: (eval_expr(cand, envs, LIB_CTX), ""), 3.0)[0]
    except Exception:
        return False
    if SOUND and (outs is None or len(rows) == 0 or len(outs) != len(rows) or len(envs) != len(rows)):
        return False                                     # contract C08: nothing missing, something checked
    return outs is not None and all(o is not None and tuple(o) == tuple(y) for o, (_, y) in zip(outs, rows))


def _self_extrapolates(cand, chk, chk_env, k, n=20):
    """metacognitive self-check (2026-12-05): a program that fits the training lengths must still run on longer
    inputs the engine makes itself (each segment = three training segments joined), and must keep the training data's
    exact output-length law (len(y) = a * len(x) + b, if the training data obey one). No labels are needed."""
    lx = [sum(len(s_) for s_ in env["X"]) for env in chk_env]
    ly = [len(y) for _, y in chk]
    law = None
    for a_ in range(5):
        b_ = ly[0] - a_ * lx[0]
        if all(y_ == a_ * x_ + b_ for x_, y_ in zip(lx, ly)):
            law = (a_, b_); break
    rng = random.Random(0)
    envs = []
    for _ in range(n):
        parts = [chk_env[rng.randrange(len(chk_env))] for _ in range(3)]
        X = tuple(tuple(t for pe in parts for t in pe["X"][j]) for j in range(k))
        envs.append({"X": X, "x": tuple(t for pe in parts for t in pe["x"])})
    try:
        outs = _run_sliced(lambda: (eval_expr(cand, envs, LIB_CTX), ""), 2.0)[0]
    except Exception:
        return False
    if outs is None or any(o is None for o in outs):
        return False
    if law is not None:
        for env, o in zip(envs, outs):
            if len(o) != law[0] * sum(len(s_) for s_ in env["X"]) + law[1]:
                return False
    return True


FAILALLOC = False
FAIL_REC = []           # {"fp", "solved": True/False/None (None = stopped early, censored), "t": CPU spent}
ESC_REC = []            # structure escalations: {"fp", "solved", "t"}
FP_NOW = [None]


def _fingerprint(td, raw):
    """a finer shape of the data, from the examples only: arity, exact output-length law, alphabet sizes, whether the
    output alphabet is inside the input's, whether every output is a rearrangement of its input"""
    from collections import Counter
    xs = [tuple(t for s_ in segs for t in s_) for segs, _, _ in raw[:300]]
    ys = [y for _, _, y in raw[:300]]
    law = None
    for c in (1, 2):
        for a_ in (0, 1, 2):
            for b_ in (-1, 0, 1, 2):
                if law is None and xs and all(len(y) == (a_ * len(x) + b_) // c for x, y in zip(xs, ys)):
                    law = (a_, b_, c)
    ain = {t for x in xs for t in x}
    aout = {t for y in ys for t in y}
    perm = bool(xs) and all(Counter(x) == Counter(y) for x, y in zip(xs, ys))
    return (td.k, law, len(ain), len(aout), aout <= ain, perm)


def _learned_stop(recs, fp, spent, rnd, checkpoints=(0.5, 1, 2, 4, 8, 16), eps=0.1, nmin=3, key="fp"):
    """conditional survival from the engine's own records of problems with the same fingerprint: the first checkpoint
    t after which fewer than eps of the problems still unsolved at t were ever solved. A stop leaves the problem UNKNOWN;
    later rounds of the fixpoint double the checkpoints, so new knowledge gets new time."""
    same = [r for r in recs if r.get(key) == fp and r["solved"] is not None]     # stopped-early outcomes are unknown
    if len(same) < nmin:
        return None, None
    scale = 2 ** max(0, rnd - 1)
    for t in checkpoints:
        t = t * scale
        if t < spent:
            continue
        alive = [r for r in same if r["t"] >= t or (r["solved"] is True and r["t"] >= t)]
        later = [r for r in alive if r["solved"] is True]
        if len(alive) >= nmin and len(later) < eps * len(alive):
            return t, (f"learned stop at {t:.2f}s: of {len(alive)} earlier problems with this data fingerprint still "
                       f"unsolved at {t:.2f}s, {len(later)} were solved later")
    return None, None


def _struct_escalate(td, full_lib, log, st_rec, chk, chk_env, fit_seen=None, hold=(), hold_env=()):
    """after every method and inducer failed: look for a structure (pointer, count, search, rank, branch) over the whole
    input as written. First the structures found on earlier problems, then synthesis from generic parts."""
    import struct_synth as SS
    import gc
    t0 = time.process_time()
    clear_memos(full_lib)                                # caches are recomputable; free them before synthesis
    for t_ in PL2.ATAB.values():
        t_.clear()
    gc.collect()
    pairs = []
    for p, y in (fit_seen if fit_seen is not None else td.fit_s)[:1000]:
        pairs.append((tuple(t for t in p if t not in ("<bos>", "=")), tuple(y)))
    found, how = None, None
    if STRUCT_MEM_ON:
        for rec in STRUCT_MEM:
            SS.ORDER = lambda t, o=rec["order"]: o.get(t, len(o))
            try:
                if all(SS.run_program(rec["program"], rec["law"], x) == y for x, y in pairs[:300]):
                    found, how = (rec["program"], rec["law"], rec["order"]), f"struct-reused:{rec['task']}"
                    break
            except Exception:
                continue
    if found is None:
        try:
            found = _run_sliced(lambda: (SS.synthesize(pairs, STRUCT_BUDGET), ""), STRUCT_BUDGET + 1.0)[0]
        except MemoryError:
            gc.collect(); found = None
            st_rec["struct_memory_limit"] = True
        how = "struct-synth"
    st_rec["struct_cpu"] = round(time.process_time() - t0, 3)
    if not found:
        st_rec["struct"] = "none"
        return None
    prog, law, order = found
    name = f"struct_{td.task}"
    m = SS.StructModule(name, prog, law, order)
    full_lib[name] = m; LIB_CTX[name] = m
    cand = ("call", name, ("x",))
    try:
        outs = eval_expr(cand, chk_env, LIB_CTX)
        ok = all(o is not None and tuple(o) == tuple(y) for o, (_, y) in zip(outs, chk))
        if SOUND and (not chk or len(outs) != len(chk)):
            ok = False                                   # contract C08
    except Exception:
        ok = False
    if ok and hold and not _exact_on(cand, hold, hold_env):
        ok = False
        st_rec["holdout_rejects"] = st_rec.get("holdout_rejects", 0) + 1
    if ok and not _self_extrapolates(cand, chk, chk_env, td.k):
        ok = False
        st_rec["self_check_rejects"] = st_rec.get("self_check_rejects", 0) + 1
    if not ok:
        del full_lib[name]; del LIB_CTX[name]
        st_rec["struct"] = "rejected"
        return None
    LIB_VER[0] += 1
    if how == "struct-synth":
        STRUCT_MEM.append({"program": prog, "law": law, "order": order, "task": td.task, "dom": DISC_DOMAIN})
    st_rec["evidence_level"] = "OBSERVED: training rows + held-out longer inputs" if hold else \
        "OBSERVED: training rows only (no longer inputs to hold out)"
    st_rec.update(status="SOLVED", strategy={"transforms": [], "inducer": "STRUCT", "found_by": how,
                                              "program": repr(prog)})
    log(f"  structure ({how}): {prog}")
    return cand, 1.0, time.process_time() - t0, how


HUMAN_PRIORITY = {            # the HUMAN condition: a person's choice of what to study first, by true task type
    "CA": 0, "CB": 0, "RI": 0, "P": 3,          # hidden-state: the decompositions unlock the rest
    "F2": 0, "F1": 1, "F3": 1,                  # classification by a machine: the flattened two-part form first
    "A": 0, "C": 1, "B": 2,                     # representations: orientation, then digit folds, then base changes
    "str": 0, "dec": 1, "bin": 1}


def _schedule(a, phase, pnames, solve_one, solved, tasks_desc_all, log):
    """one phase under a fixed total CPU budget (a.phase_budget x tasks), shared out by a policy (2026-12-06):
    direct     cycle through the unsolved problems in their order
    random     give the next slice to a random unsolved problem
    human      groups = true task types (from the task descriptions, which the engine never reads otherwise), studied
               in a person's priority order: one representative gets a large slice; if it is solved the rest of its
               group gets small slices (the knowledge it produced is already in the library, methods, rules)
    autonomous the same, but the groups are the engine's own failure causes after the probe pass: the certificates
               with which its learners refused the problem and the coarse data shape (arity, length law); largest group
               first, simplest instance (alphabet sizes) first inside a group
    random_sweep  ablation: random, plus the sweep below
    v2 (2026-12-06, after dev1): human and autonomous sweep every open problem with a small slice after any admission
    All policies start with the same probe pass and end by cycling the remaining budget like direct."""
    global STRUCT_BUDGET, DISC_ROUND
    B = a.phase_budget * len(pnames)
    rng = random.Random(f"{a.order}:{phase}:{a.policy}")
    spent = lambda: sum(TASK_LIFE.get(n, 0.0) for n in pnames)
    sched = {"policy": a.policy, "budget": B, "steps": []}
    SCHEDULE_LOG.append(sched)

    def open_():
        return [n for n in pnames if n not in solved and DISC_STATUS.get(n, {}).get("status") != "IMPOSSIBLE"]

    def give(n, allowance, rnd):
        global STRUCT_BUDGET, DISC_ROUND
        left = B - spent()
        if n in solved or left <= 0.05:
            return False
        allowance = min(allowance, left)
        TASK_CPU[n] = (TASK_BUDGET or 20.0) - allowance          # budget ledger: this call may use `allowance`
        STRUCT_BUDGET = max(0.5, allowance / 2)
        DISC_ROUND = rnd
        t_ = spent()
        ok = solve_one(n, rnd)
        sched["steps"].append([n, round(allowance, 2), round(spent() - t_, 3), bool(ok)])
        return ok
    sweep_on = a.policy in ("human", "autonomous", "random_sweep")

    def sweep(first):
        """after an admission the library, methods and rules have changed: every open problem gets a small slice,
        the members of the solved problem's group first (only the new part of the search is new work under DELTA)"""
        changed = True
        while changed and spent() < B - 0.05:
            changed = False
            for m in sorted(open_(), key=lambda m: (m not in first,)):
                if give(m, a.small, rnd):
                    changed = True

    def try_(n, allowance, group=()):
        ok = give(n, allowance, rnd)
        if ok and sweep_on:
            sweep(set(group))
        return ok
    for n in pnames:                                           # probe pass, identical for every policy
        give(n, a.probe, 1)                                    # (the probe pass itself visits everyone)
    rnd = 2
    if a.policy in ("human", "autonomous"):
        groups = {}
        for n in open_():
            st = DISC_STATUS.get(n, {})
            fp = st.get("fingerprint") or []
            if a.policy == "human":
                key = (tasks_desc_all.get(n, "?").split()[0],)
            else:                                              # the shared deficit: why the learners refused, and
                key = (tuple(st.get("certs") or []), str(fp[:2]))    # the coarse shape (arity, length law)
            groups.setdefault(key, []).append(n)
        size = lambda n: (lambda fp: (fp[2] * fp[3]) if len(fp) >= 4 else 99)(DISC_STATUS.get(n, {}).get("fingerprint") or [])
        if a.policy == "human":
            order = sorted(groups, key=lambda k: (HUMAN_PRIORITY.get(k[0], 5), -len(groups[k])))
        else:
            order = sorted(groups, key=lambda k: -len(groups[k]))
            for k in order:                                    # simplest instance of a deficit first (alphabet sizes)
                groups[k].sort(key=size)
        sched["groups"] = [[list(map(str, k)), groups[k]] for k in order]
        for k in order:
            for rep in [m for m in groups[k] if m not in solved][:a.reps]:
                if spent() >= B:
                    break
                if try_(rep, a.big, groups[k]):
                    break
        rnd += 1
        cyc = [m for k in order for m in groups[k]]
    else:
        cyc = list(pnames)
    stall = 0
    while spent() < B - 0.05 and open_() and rnd < 40:
        before = spent()
        if a.policy in ("random", "random_sweep"):
            try_(rng.choice(open_()), a.slice)
        else:
            for n in [m for m in cyc if m in open_()]:
                try_(n, a.slice)
        rnd += 1
        stall = stall + 1 if spent() - before < 0.05 else 0
        if stall >= 3:
            break
    sched["spent"] = round(spent(), 2)
    log(f"[schedule {a.policy}: spent {spent():.1f}s of {B:.0f}s, solved {sum(n in solved for n in pnames)}/{len(pnames)}]")


SCHEDULE_LOG = []
ALLOC_OFF = False        # AKD knob: no learned allocation / learned stop (the problem uses its whole allowance)
AKD_LOG = []
AKD_PRE, AKD_BORN = set(), set()       # methods known before / first made during the engine's own experiments


# AKD-0 (2026-12-06): why did a problem fail? Every limit that can end a search is a knob of the engine (time, view cap,
# transform depth, structure-synthesis allowance); the engine records which limit ended each search (its stop cause). Hypotheses are "knob k excluded the solution" for every knob,
# plus two that no knob can test: the representation cannot express it (H_repr) and the data do not determine it (H_data,
# supported when candidates fit the training rows but failed the held-out longer ones). An experiment relaxes one knob
# with the same extra CPU; the first knob tried is the one the stop cause names, then the rest by cost.
def _knobs():
    g = globals()
    return {"time": {"ALLOC_OFF": True},                               # only more CPU (allocation cannot cut it)
            "depth": {"DISC_DEPTH": g["DISC_DEPTH"] + 1},
            "cap": {"DISC_CAP": g["DISC_CAP"] * 4},
            "struct": {"STRUCT_BUDGET": None},                        # structure synthesis gets the whole allowance
            "vocab": {"_VOCAB": True, "DISC_CAP": g["DISC_CAP"] * 4}}                                # every one-argument module as a view (below)


_VOCAB = False
GOAL_SEARCH = True      # with _VOCAB: search views for the state learner's necessary conditions first
GOAL_NODES = 20000
LAW_MODE = False        # META-1 (2026-12-07): observed equivalences of view segments become rewrite laws that prune search
LAW_INDEX = {}          # first step of p -> law keys
LAWS = {}               # (p, q) segment pair -> {"tasks": set, "refuted": [task...], "uses": int}
LAW_STATS = {"pruned": 0, "checked": 0, "observed": 0, "refutations": 0}
LAW_TASKS = [0]
LAW_SUPPORT = 3         # distinct problems on which p and q gave the same view, before the law prunes
META = False            # META-0 (2026-12-07): a view the engine discovered becomes a one-step operator of its own search
MACROS = []             # tuples of primitive view steps
MACRO_LOG = []


def _c_functional(rows):
    """no two rows with the same view input and conflicting known outputs. Known labels of one input are merged
    cumulatively (contract C31: None, 0, 1 at one position is a conflict between the 2nd and 3rd row)"""
    seen = {}
    for segs, ops, y in rows:
        k = (segs, ops)
        z = seen.get(k)
        if z is None:
            seen[k] = list(y)
            continue
        if len(z) != len(y):
            return False
        for i, b in enumerate(y):
            if b is None:
                continue
            if z[i] is None:
                z[i] = b
            elif z[i] != b:
                return False
    return True


def _c_digits(rows):
    return all(all(str(t).isdigit() for s_ in segs for t in s_) and all(t is not None and str(t).isdigit() for t in y)
               for segs, _, y in rows)


# AKD-1 (2026-12-06): every learner states its necessary conditions in one form: (name, check on view rows, status).
# "theorem": violating it proves no hypothesis of that learner fits; "domain": the learner is defined only there.
# One discovery procedure reads this table for every learner; no learner has its own discovery code.
# STATE: one_seq + len_eq + causal are also sufficient for the existence of a consistent Mealy machine on the observed
# rows (the prefix-tree machine, contract P06) - so a STATE refusal on such a view is a learner limit (size or search),
# never "no machine exists".
CONTRACTS = {
    "*": [("functional", _c_functional, "theorem: no function maps one input to two outputs")],
    "STATE": [("one_seq", lambda rows: all(len(segs) == 1 for segs, _, _ in rows), "domain"),
              ("len_eq", lambda rows: all(len(segs[0]) == len(y) for segs, _, y in rows), "theorem: one output per input symbol"),
              ("causal", lambda rows: _causal([(segs[0], y) for segs, _, y in rows]), "theorem: y_t depends on x_1..x_t")],
    "FOLD": [("digits", _c_digits, "domain")],
    "PLAN": [],
}
CONTRACT_TARGETS = ("STATE", "FOLD")        # learners whose contract says more than "*" (the view search aims at these)


def _contract_ok(ind, rows):
    """(status, contract): OK; VIOLATED (a stated necessary condition fails on these rows: evidence); ERROR or
    UNKNOWN_RESOURCE (the check itself failed: no evidence either way - contract C33)"""
    if not rows:
        return "VIOLATED", "empty"
    for name, chk, _ in CONTRACTS["*"] + CONTRACTS.get(ind, []):
        try:
            if not chk(rows):
                return "VIOLATED", name
        except MemoryError:
            return "UNKNOWN_RESOURCE", name
        except Exception:
            return "ERROR", name
    return "OK", None


def _state_pre(rows):
    """the state learner's necessary conditions on a view: one input sequence, one output symbol per input symbol,
    and outputs that depend only on the input so far (_causal)"""
    if not rows or any(len(segs) != 1 for segs, _, _ in rows):
        return False
    pairs = [(segs[0], y) for segs, _, y in rows]
    return all(len(x) == len(y) for x, y in pairs) and _causal(pairs)
VOCAB_KEYS = ([("IN", "?"), ("UNDO", "?")] + [(k_, ("call", "?", ("X", j_))) for k_ in ("PREX", "SUFX") for j_ in range(4)]
              + [(k_, ("X", j_)) for k_ in ("PREX", "SUFX") for j_ in range(4)])
VOCAB_RULES = False     # AKD-1: the existing rules (FLAT, LASTOF) join the vocabulary too


def _first_knob(cause):
    c = str(cause or "")
    if "view cap" in c:
        return "cap"
    if c.startswith("strategy space exhausted"):
        return "depth"
    return "time"                                          # the deadline (budget, deferral, learned stop) ended it


def _akd(a, phase, pnames, solve_one, solved, log, dom=None):
    global STRUCT_BUDGET, DISC_ROUND, DISC_DOMAIN
    g = globals()
    rec = {"phase": phase, "mode": a.akd, "tasks": {}}
    AKD_LOG.append(rec)
    opened = [n for n in pnames if n not in solved and DISC_STATUS.get(n, {}).get("status") != "IMPOSSIBLE"]
    for m_ in METHODS:                                     # what the engine learned outside its own experiments
        if m_ not in AKD_BORN:
            AKD_PRE.add(m_)
    pre = AKD_PRE
    for n in opened:
        if n in solved:                                    # solved meanwhile by transfer from another experiment
            rec["tasks"][n] = {"solved_before_experiments": True}
            continue
        st = DISC_STATUS.get(n, {})
        if dom:
            DISC_DOMAIN = dom[n]
        r = {"stop_cause": st.get("cause"), "holdout_rejects": st.get("holdout_rejects", 0),
             "certs": list(st.get("certs") or []), "experiments": []}
        if a.akd == 1:
            first = _first_knob(st.get("cause"))
            order = [first] + [k for k in ("time", "cap", "depth", "struct") if k != first]
            r["hypotheses"] = ["limit:" + k for k in order] + ["repr", "learner", "data"]
            plan = [(k, a.akd_x) for k in order] + [("vocab", a.akd_x)]   # repr standing: its learning goal
        elif a.akd == 2:                                   # control: the same extra CPU, default knobs, one call
            plan = [("time", a.akd_x * 5)]
        else:                                              # oracle: everything relaxed, a large allowance
            plan = [("all", a.akd_oracle)]                 # every limit relaxed, the vocabulary not extended
        for k, x in plan:
            sets = {"ALLOC_OFF": True}                     # every experiment may use its whole allowance
            for kk in ({q: v for q, v in _knobs().items() if q != "vocab"} if k == "all" else {k: _knobs()[k]}).values():
                sets.update(kk)
            old = {v: g[v] for v in sets}
            for v, val in sets.items():
                g[v] = (x if val is None else val)
            added = []
            if g.get("_VOCAB"):                            # the representation hypothesis' learning goal: a view
                for key in VOCAB_KEYS:                     # from any existing one-argument module, without waiting
                    if key not in METHODS:                 # for two solutions to abstract it from
                        METHODS[key] = {"from": ["akd"], "tasks": [], "abstracted_from": []}; added.append(key)
            TASK_CPU[n] = (TASK_BUDGET or 20.0) - x
            if "STRUCT_BUDGET" not in sets:
                STRUCT_BUDGET = max(0.5, min(15.0, x / 2))
            DISC_ROUND = 1
            t_ = TASK_LIFE.get(n, 0.0)
            try:
                ok = solve_one(n, 90)
            finally:
                for v, val in old.items():
                    g[v] = val
                for key in added:                          # the hole goes; a concrete method found with it stays
                    METHODS.pop(key, None)                 # (extracted from the solution as usual)
            for m_ in METHODS:
                if m_ not in AKD_PRE:
                    AKD_BORN.add(m_)
            r["experiments"].append({"knob": k, "allowance": x, "cpu": round(TASK_LIFE.get(n, 0.0) - t_, 3),
                                     "solved": bool(ok), "cause_after": DISC_STATUS.get(n, {}).get("cause")})
            if ok:
                break
        if a.akd == 1:
            hit = [e_["knob"] for e_ in r["experiments"] if e_["solved"]]
            hr = DISC_STATUS.get(n, {}).get("holdout_rejects", 0)
            gv = DISC_STATUS.get(n, {}).get("goal_views") or {}
            lrn = [str(x_) for x_ in (gv.get("learner") or [])]
            used = [tuple(t_) for t_ in (DISC_STATUS.get(n, {}).get("strategy") or {}).get("transforms", [])] if hit else []
            born = [t_ for t_ in used if t_ not in pre and t_ in METHODS]
            if born:
                r["uses_methods_born_in_experiments"] = [list(map(str, t_)) for t_ in born]
            r["diagnosis"] = (("repr:repaired by vocab" if hit[0] == "vocab" else
                               "transfer:from experiments" if born else "limit:" + hit[0]) if hit
                              else "data" if hr > 0
                              else ("learner:" + ("budget" if any("BUDGET" in x_ for x_ in lrn) else "refused"))
                              if gv.get("passing") else "repr")   # a view meets the learner's conditions: the learner failed
            r["holdout_rejects_after"] = hr
        rec["tasks"][n] = r
        log(f"  [akd {a.akd}] {n}: " + (r.get("diagnosis") or str([e_["solved"] for e_ in r["experiments"]]))
            + f" goal={DISC_STATUS.get(n, {}).get('goal_views')}")


MEMO_CAP = None         # deterministic memory policy (2026-12-07): cache entries counted at task boundaries
MEMO_LOG = []


def _mem_policy(lib, n, log):
    """caches are recomputable; the address-space limit is not deterministic (a MemoryError depends on the exact heap).
    So at every task boundary the counted cache size decides, the same way in every run, whether caches are emptied."""
    ent = sum(len(m.memo) for m in lib.values()) + sum(len(t_) for t_ in PL2.ATAB.values())
    try:
        vm = int(open("/proc/self/status").read().split("VmSize:")[1].split()[0]) // 1024
    except Exception:
        vm = -1
    MEMO_LOG.append((n, ent, vm))
    if MEMO_CAP is not None and ent > MEMO_CAP:
        clear_memos(lib)
        for t_ in PL2.ATAB.values():
            t_.clear()
        import gc; gc.collect()
        log(f"  caches emptied at {ent} entries (deterministic memory policy)")


MEMERR = []
CALIB = []              # per solve call: real CPU, virtual seconds, work counts (calibration of the work clock)
FORK_CPU = [0.0]        # CPU of controlled-experiment children (not in this process's own CPU time)


def _law_key(ts, other):
    """two views from the root that were equal on every row of a problem: (p, q), p the one to drop (longer, or later
    in a fixed order). Anchored at the root: the law says nothing about the same steps after another prefix."""
    p, q = tuple(ts), tuple(other)
    if (len(q), repr(q)) > (len(p), repr(p)):
        p, q = q, p
    return (p, q) if p != q else None


def _contains(ts, p):
    """the law's left side is a prefix of ts (then ts = p+Y repeats q+Y, which the search reaches first)"""
    return ts[:len(p)] == p


def _law_falsify(p, q, rows, lib, n_rows=200):
    """try to refute p == q as functions: apply both to random rows over the problem's own symbols (any lengths, any
    order), not to the problem's data. True only if no row tells them apart and both apply."""
    import random as _r
    if not rows:
        return False
    rr = _r.Random(int.from_bytes(__import__("hashlib").sha256(repr((p, q)).encode()).digest()[:8], "big"))
    k = len(rows[0][0])
    sym_x = sorted({t for segs, _, _ in rows for s_ in segs for t in s_}) or ["0"]
    sym_y = sorted({t for _, _, y in rows for t in y if t is not None}) or ["0"]
    syn = []
    for _ in range(n_rows):
        L_ = rr.randint(0, 10)
        segs = tuple(tuple(rr.choice(sym_x) for _ in range(rr.randint(0, 10))) for _ in range(k))
        y = tuple(rr.choice(sym_y + sym_x) for _ in range(L_ if rr.random() < 0.5 else len(segs[0]) if segs else 0))
        syn.append((segs, rr.choice(rows)[1], y))
    syn += list(rows)

    def apply(seq):
        cur = syn
        for t in seq:
            cur = _tf_apply(t, cur, lib)
            if cur is None:
                return None
        return cur
    try:
        a_, b_ = apply(p), apply(q)
    except Exception:
        return "na"
    if a_ is None or b_ is None:
        return "na"                                       # not applicable to arbitrary rows: no evidence either way
    return "same" if a_ == b_ else "differ"


def _law_verify(task):
    import hashlib
    return hashlib.sha256(("law:" + task).encode()).digest()[0] % 5 == 0


def _law_prunes(ts, task, verify):
    """True if an active law says ts repeats a view the search reaches anyway (ts with p replaced by q). Laws are
    hypotheses from observation: on every 5th problem none prunes, so a false law can still meet its counterexample."""
    if not LAW_MODE or verify:
        return False
    for (p, q) in (LAW_INDEX.get(ts[0], ()) if ts else ()):
        L = LAWS[(p, q)]
        if L["refuted"] or L.get("verified") is None:
            continue                                     # active: seen on >= LAW_SUPPORT problems, never refuted
        if _contains(ts, p):
            L["uses"] += 1
            LAW_STATS["pruned"] += 1
            return True
    return False


def _fork_try(fn):
    """run fn in a child process from exactly this state; the parent's state is untouched (controlled experiment)"""
    import os as _os
    sys.stdout.flush(); sys.stderr.flush()
    r, w = _os.pipe()
    pid = _os.fork()
    if pid == 0:
        _os.close(r)
        try:
            res = fn()
        except BaseException as e_:                      # MemoryError included: reported, not hidden
            res = {"error": repr(e_)[:300]}
        sys.stdout.flush()
        data = json.dumps(res, default=str).encode()
        while data:
            k_ = _os.write(w, data); data = data[k_:]
        _os._exit(0)
    _os.close(w)
    buf = b""
    while True:
        c_ = _os.read(r, 65536)
        if not c_:
            break
        buf += c_
    _os.close(r)
    _, status, ru = _os.wait4(pid, 0)
    try:
        out = json.loads(buf.decode() or "{}")
    except Exception:
        out = {"error": f"child exit status {status}"}
    out["child_cpu"] = round(ru.ru_utime + ru.ru_stime, 3)
    FORK_CPU[0] += out["child_cpu"]
    return out


def _with_vocab(rules, lib=None):
    """open the vocabulary (and, for AKD-1, the existing rules); returns an undo function"""
    added, lib_added = [], []
    for key in VOCAB_KEYS + ([("FLAT",), ("LASTOF",)] if rules else []):
        if key not in METHODS:
            METHODS[key] = {"from": ["akd"], "tasks": [], "abstracted_from": []}; added.append(key)
    if rules and "last" not in LIB_CTX:                  # the rule's selector, where admission looks for callees too
        LIB_CTX["last"] = _LastModule(); lib_added.append("last")
        if lib is not None:
            lib["last"] = LIB_CTX["last"]

    def undo(keep_used=()):
        for key in added:
            if key not in keep_used:
                METHODS.pop(key, None)
            else:
                METHODS[key]["from"] = ["akd"]; METHODS[key]["rule"] = "joined from the vocabulary by a solution"
        if lib_added and ("LASTOF",) not in keep_used:
            LIB_CTX.pop("last", None)
            if lib is not None:
                lib.pop("last", None)
    return undo


def _akd1(a, pnames, solve_one, solved, log, dom, lib):
    """AKD-1: (A) controlled diagnosis - every intervention forks from the same state, nothing carries over;
    (B) learning - the contract-guided search, knowledge kept, then a transfer sweep with the ordinary search;
    (C) ablation - every transfer solve is re-run from the post-learning state with the experiment-born knowledge removed."""
    global STRUCT_BUDGET, DISC_ROUND, DISC_DOMAIN, _VOCAB, GOAL_SEARCH, ALLOC_OFF
    rec = {"phase": "end", "mode": 4, "tasks": {}, "learning": {}, "ablation": {}}
    AKD_LOG.append(rec)
    opened = [n for n in pnames if n not in solved and DISC_STATUS.get(n, {}).get("status") != "IMPOSSIBLE"]
    pre_methods, pre_lib = set(METHODS), set(LIB_CTX)
    x = a.akd_x

    def prep(n, allowance):
        global STRUCT_BUDGET, DISC_ROUND, DISC_DOMAIN
        DISC_DOMAIN = dom[n]
        TASK_CPU[n] = (TASK_BUDGET or 20.0) - allowance
        STRUCT_BUDGET = max(0.5, min(15.0, allowance / 2))
        DISC_ROUND = 1

    def arm(kind):
        global _VOCAB, GOAL_SEARCH, ALLOC_OFF
        ALLOC_OFF = True
        if kind == "contract":
            _VOCAB, GOAL_SEARCH = True, True
            return _with_vocab(rules=a.vocab_rules, lib=lib)
        if kind == "nocontract":                          # the same vocabulary, learners on every view (no contract)
            _VOCAB, GOAL_SEARCH = True, False
            return _with_vocab(rules=a.vocab_rules, lib=lib)
        _VOCAB, GOAL_SEARCH = False, False                # time: the same CPU, nothing else
        return lambda keep_used=(): None

    def run(n, kind, allowance):
        t_ = TASK_LIFE.get(n, 0.0)
        prep(n, allowance)
        undo = arm(kind)
        try:
            ok = solve_one(n, 90)
        finally:
            used = set(tuple(t_) for t_ in (DISC_STATUS.get(n, {}).get("strategy") or {}).get("transforms", [])) if n in solved else set()
            undo(keep_used=used)
            globals().update(_VOCAB=False, GOAL_SEARCH=True, ALLOC_OFF=False)
        if ok and n in solved:                            # judged now (the run's final judging comes later)
            g_ = globals()
            try:
                solved[n]["judge"] = judge(g_["tds"][n], g_["exprs"][n], lib)
            except MemoryError:
                solved[n]["judge"] = {"memory": 0.0}
        st = DISC_STATUS.get(n, {})
        return {"solved": bool(ok), "strict": bool(ok) and _strict_ok(solved.get(n)), "judge": (solved.get(n) or {}).get("judge"),
                "cpu": round(TASK_LIFE.get(n, 0.0) - t_, 3),
                "goal_views": st.get("goal_views"), "strategy": (st.get("strategy") or {}).get("transforms"),
                "cause": st.get("cause")}

    # (A) controlled diagnosis, same starting state for every intervention
    if a.akd_diag:
        for n in opened:
            r = {"stop_cause": DISC_STATUS.get(n, {}).get("cause"), "certs": list(DISC_STATUS.get(n, {}).get("certs") or []),
                 "hypotheses": ["repr:view (contract-guided)", "repr:view (no contract)", "limit:time", "learner", "data"]}
            for kind in ("contract", "nocontract", "time"):
                r[kind] = _fork_try(lambda: run(n, kind, x))
            c_ = r["contract"]; gv = c_.get("goal_views") or {}
            r["diagnosis"] = ("time" if r["time"].get("strict") else
                              "repr:view found by contract" if c_.get("strict") else
                              "repr:view found without contract only" if r["nocontract"].get("strict") else
                              "learner:" + ("budget" if any("BUDGET" in str(l_) for l_ in gv.get("learner", [])) else "refused")
                              if gv.get("passing") else
                              "data" if DISC_STATUS.get(n, {}).get("holdout_rejects", 0) > 0 else
                              "unexplained (no view meets a learner contract)")
            rec["tasks"][n] = r
            log(f"  [akd1 diag] {n}: {r['diagnosis']}  contract={c_.get('strict')} nocontract={r['nocontract'].get('strict')} time={r['time'].get('strict')}")
    # (B) learning: knowledge accumulates
    tl0 = time.process_time()
    pair_pref = tuple(p_ for p_ in a.akd_pair.split(",") if p_)
    rec["pairs"] = {}
    for n in opened:
        if n in solved:
            continue
        if pair_pref and n.startswith(pair_pref) and (META or LAW_MODE):
            def without():                                 # the same state, the learned knowledge not used
                globals().update(META=False, LAW_MODE=False)
                return run(n, "contract", x)
            pw = _fork_try(lambda: run(n, "contract", x))
            po = _fork_try(without)
            rec["pairs"][n] = {"with": {k_: pw.get(k_) for k_ in ("strict", "cpu", "error", "child_cpu")},
                               "without": {k_: po.get(k_) for k_ in ("strict", "cpu", "error", "child_cpu")},
                               "nodes_with": (pw.get("goal_views") or {}).get("nodes"),
                               "nodes_without": (po.get("goal_views") or {}).get("nodes")}
            log(f"  [pair] {n}: with={pw.get('strict')} without={po.get('strict')}")
        rec["learning"][n] = run(n, "contract", x)
    born_m = set(METHODS) - pre_methods
    for n in opened:                                       # transfer sweep: ordinary search, the new knowledge in it
        if n in solved:
            continue
        r_ = run(n, "time", a.small)
        r_["sweep"] = True
        rec["learning"][n] = r_ if r_["solved"] else rec["learning"].get(n, r_)
        if r_["solved"]:
            rec["learning"][n]["sweep"] = True
    rec["learning_cpu"] = round(time.process_time() - tl0, 3)
    rec["diagnosis_cpu_children"] = round(FORK_CPU[0], 3)
    born_m = set(METHODS) - pre_methods
    born_l = set(LIB_CTX) - pre_lib
    rec["born"] = {"methods": sorted(map(str, born_m)), "modules": sorted(born_l)}
    # (C) ablation of the acquired knowledge, for every problem the learning pass solved
    for n, r_ in (rec["learning"].items() if a.akd_ablate else []):
        if not r_.get("solved"):
            continue
        uses = [t_ for t_ in (r_.get("strategy") or []) if tuple(t_) in born_m or (len(t_) > 1 and str(t_[1]) in born_l)]
        if not uses:
            continue

        def ablate():
            for m_ in born_m:
                METHODS.pop(m_, None)
            for m_ in born_l:
                LIB_CTX.pop(m_, None); lib.pop(m_, None)
            bad = lambda ts_: any(tuple(t_) in born_m or (len(t_) > 1 and str(t_[1]) in born_l) for t_ in ts_)
            DISC_MEM[:] = [r2 for r2 in DISC_MEM if not bad(r2["t"])]     # remembered strategies that use it go too
            for k_ in [k_ for k_ in DISC_STATS if bad(k_[1])]:
                DISC_STATS.pop(k_)
            for k_ in [k_ for k_ in DISC_COST if bad(k_[0])]:
                DISC_COST.pop(k_)
            solved.pop(n, None)
            DISC_STATUS.get(n, {}).pop("_done", None)
            return run(n, "time", x)
        rec["ablation"][n] = {"uses_born": [list(map(str, t_)) for t_ in uses], **_fork_try(ablate)}
        log(f"  [akd1 ablation] {n}: without the experiment-born knowledge solved={rec['ablation'][n].get('strict')}")
    # (D) META: every learning solve whose view was built with learned macros, re-run without any macro
    rec["macros"] = [dict(m_) for m_ in MACRO_LOG]
    rec["macro_ablation"] = {}
    for n, r_ in (rec["learning"].items() if a.akd_ablate else []):
        mu = ((r_.get("goal_views") or {}).get("macros_used") or [])
        if not (r_.get("solved") and mu):
            continue

        def ablate_m():
            """back to what the engine knew before the learning pass (macros, methods and modules born in it, and the
            remembered strategies that use them, all gone); then the fixed discovery with the same allowance"""
            MACROS.clear()
            for m_ in born_m:
                METHODS.pop(m_, None)
            for m_ in born_l:
                LIB_CTX.pop(m_, None); lib.pop(m_, None)
            bad = lambda ts_: any(tuple(t_) in born_m or (len(t_) > 1 and str(t_[1]) in born_l) for t_ in ts_)
            DISC_MEM[:] = [r2 for r2 in DISC_MEM if not bad(r2["t"])]
            for k_ in [k_ for k_ in DISC_STATS if bad(k_[1])]:
                DISC_STATS.pop(k_)
            for k_ in [k_ for k_ in DISC_COST if bad(k_[0])]:
                DISC_COST.pop(k_)
            solved.pop(n, None)
            DISC_STATUS.get(n, {}).pop("_done", None)
            return run(n, "contract", x)
        rec["macro_ablation"][n] = {"macros_used": mu, **_fork_try(ablate_m)}
        log(f"  [meta ablation] {n}: without learned macros solved={rec['macro_ablation'][n].get('strict')}")
    rec["all_children_cpu"] = round(FORK_CPU[0], 3)


def _strict_ok(srec):
    j = (srec or {}).get("judge")
    return bool(j) and "memory" not in j and min(j.values()) == 1.0


def solve_disc(td, full_lib, log):
    t0 = time.process_time()
    left = (TASK_BUDGET - TASK_CPU.get(td.task, 0.0)) if TASK_BUDGET else LEAN_BUDGET
    st_rec = DISC_STATUS.setdefault(td.task, {"attempts": 0, "concluded": {}, "transfer_from": []})
    stop_note = None
    if not DISC_LEARN:
        SAMPLE_PRIOR.clear()
        import fsm as FSM
        FSM.EVIDENCE_PRIOR.clear()
    # metacognition 1: is there any function at all? (the same input with two outputs proves there is none)
    seen = {}
    for p, y in td.fit_s:
        if p in seen and seen[p] != y:
            st_rec.update(status="IMPOSSIBLE", cause="data: one input, two outputs",
                          certificate={"input": list(p), "outputs": [list(seen[p]), list(y)]})
            log(f"  IMPOSSIBLE: input {''.join(p)} has outputs {''.join(seen[p])} and {''.join(y)}")
            return None, 0.0, time.process_time() - t0, "IMPOSSIBLE"
        seen[p] = y
    # held-out longer inputs (2026-12-05): the longest training inputs are never shown to any learner; a candidate is
    # accepted only if it is exact on all of them. A program that only fits the lengths it saw (Dyck-1 as a bounded
    # counter) fails here, inside the training data, and the problem stays UNKNOWN.
    lens = sorted(len(p) for p, _ in td.fit_s)
    cut = lens[int(0.85 * (len(lens) - 1))]
    if HOLDOUT and cut >= lens[-1] and lens[0] < lens[-1]:
        cut = lens[-1] - 1
    fit_seen = [(p, y) for p, y in td.fit_s if len(p) <= cut] if (HOLDOUT and lens[0] < lens[-1]) else list(td.fit_s)
    hold = [(p, y) for p, y in td.fit_s if len(p) > cut][:300] if (HOLDOUT and lens[0] < lens[-1]) else []
    hold = [(p, y) for p, y in hold if len(envp(p, td.kind, td.k)["X"]) == td.k]
    hold_env = [envp(p, td.kind, td.k) for p, _ in hold]
    step = max(1, len(fit_seen) // DISC_NV)
    raw = []
    for p, y in fit_seen[::step][:DISC_NV]:
        env = envp(p, td.kind, td.k)
        if len(env["X"]) != td.k:
            continue
        raw.append((tuple(tuple(s_) for s_ in env["X"]), tuple(t for t in p if t in ("+", "*", "-")), tuple(y)))
    chk = [(p, y) for p, y in fit_seen[::max(1, len(fit_seen) // 200)] if len(envp(p, td.kind, td.k)["X"]) == td.k][:200]
    chk_env = [envp(p, td.kind, td.k) for p, _ in chk]
    st_rec["holdout"] = {"cut_len": cut, "rows": len(hold)} if hold else None
    from collections import OrderedDict
    views = OrderedDict({(): raw})                      # transform sequence -> rows; a bounded cache (memory, 2026-12-05):
    VIEW_KEEP = 48                                      # views are rebuilt from their parent when needed again
    if ("FLAT",) in METHODS:
        flat_rows = []
        for p, y in fit_seen[::step][:DISC_NV]:
            body = tuple(t for t in p if t not in ("<bos>", "="))
            flat_rows.append(((body,), (), tuple(y)))
        if any(len(segs) != 1 for segs, _, _ in raw) or len(raw) < len(flat_rows):
            views[("FLAT",)] = flat_rows
    sigs = {_sig(raw): ()}
    done = st_rec.setdefault("_done", {})               # (ts, inducer) -> concluded status (kept across rounds)
    nxt_slice = st_rec.setdefault("_slice", {})
    cap_hit = [False]
    certs_here = set()

    def deadline():
        return time.process_time() - t0 > left

    probes = {(): raw[:60]}                             # transform sequence -> 60-row probe (cheap, for search)
    if ("FLAT",) in views:
        probes[("FLAT",)] = views[("FLAT",)][:60]

    def probe(ts):
        if ts in probes:
            return probes[ts]
        par = probe(ts[:-1])
        if par is None:
            probes[ts] = None; return None
        r60 = _run_sliced(lambda: (_tf_apply(ts[-1], par, full_lib), ""), 0.5)[0]
        if r60 is not None:
            s = _sig(r60)
            if s in sigs and sigs[s] != ts:
                # equal on the probe: drop only if equal on every row (contract C02), else keep both
                if SOUND and not _same_view(materialise_full(ts), materialise(sigs[s])):
                    pass
                else:
                    if LAW_MODE:                         # evidence for a law: two segments, one view
                        k_ = _law_key(ts, sigs[s])
                        if k_ is not None:
                            if k_ not in LAWS:
                                LAW_INDEX.setdefault(k_[0][0], []).append(k_)
                            L_ = LAWS.setdefault(k_, {"tasks": set(), "refuted": [], "uses": 0, "verified": None})
                            L_["tasks"].add(td.task); LAW_STATS["observed"] += 1
                            if L_["verified"] is None and not L_["refuted"] and len(L_["tasks"]) >= LAW_SUPPORT:
                                v_ = _law_falsify(k_[0], k_[1], probe(()), full_lib)
                                LAW_STATS["checked"] += 1
                                L_["verified"] = v_
                                if v_ == "differ":
                                    L_["refuted"].append("random rows")
                    r60 = None                           # observationally equal to a view already held
            else:
                sigs[s] = ts
                if LAW_MODE and len(ts) >= 1:            # counterexample: a law's two sides both computed here differ
                    for (p, q) in list(LAW_INDEX.get(ts[0], ())):
                        L_ = LAWS[(p, q)]
                        if L_["refuted"] or not _contains(ts, p):
                            continue
                        alt = q + ts[len(p):]
                        if alt in probes and probes[alt] is not None and _sig(probes[alt]) != s:
                            L_["refuted"].append(td.task); LAW_STATS["refutations"] += 1
        probes[ts] = r60
        return r60

    def materialise_full(ts):
        par = materialise(ts[:-1])
        return None if par is None else _run_sliced(lambda: (_tf_apply(ts[-1], par, full_lib), ""), 2.0)[0]

    def materialise(ts):
        """full rows of a view, computed only when an inducer is about to run on it"""
        if ts in views:
            return views[ts]
        if probe(ts) is None:
            return None
        par = materialise(ts[:-1])
        rows = None
        if par is not None:
            rows = _run_sliced(lambda: (_tf_apply(ts[-1], par, full_lib), ""), 2.0)[0]
        views[ts] = rows
        while len(views) > VIEW_KEEP:
            k_ = next(k for k in views if k not in ((), ("FLAT",)))
            del views[k_]
        return rows

    def attempt(ts, ind, slice_, rnd):
        key = _attempt_key(ts, ind)   # key = (ts, ind, KNOW_VER (contract C16; delta keys when DELTA)
        if key in done or deadline():
            return None
        if ind != "STATE" and any(t[0] in ("FLAT", "LASTOF") for t in ts):
            done[key] = "NA"; return None
        rows = materialise(ts)
        if rows is None:
            done[key] = "NA"; return None
        st_rec["attempts"] += 1
        tag = "".join(f"{t[0]}{'' if len(t) < 2 else t[1] if isinstance(t[1], str) else format(_stable_id(t[1]), "x")[:12]}{t[2] if len(t) > 2 else ''}" for t in ts) + ind
        st_rec["_last"] = 0.0
        if all(len(y) == 0 for _, _, y in rows):
            e, status = None, "SOLVED-EMPTY"
        else:
            sl = min(slice_, left - (time.process_time() - t0))
            ta = time.process_time()
            try:
                # hard CPU slice for every inducer (the planners' learned module facts are interrupt-safe, plan2.py)
                e, status = _run_sliced(IND_FN[ind], sl, td, rows, full_lib, sl, rnd, log, tag)
            except MemoryError:
                clear_memos(full_lib); e, status = None, "BUDGET"
            except Exception as ex:
                e, status = None, "EXHAUSTED"
            st_rec["_last"] = time.process_time() - ta
            if DISC_TRACE:
                log(f"    try {tag} slice {sl:.2f} -> {status} {st_rec['_last']:.3f}s")
        unit = None
        if isinstance(e, tuple) and e and e[0] == "unit":
            _, name, unit = e
            full_lib[name] = unit; LIB_CTX[name] = unit
            e = ("call", name, ("X", 0))
        if status in ("SOLVED", "SOLVED-EMPTY"):
            cand = _lift_all(ts, e)
            try:
                outs = eval_expr(cand, chk_env, LIB_CTX)
                ok = all(o is not None and tuple(o) == tuple(y) for o, (_, y) in zip(outs, chk))
                if SOUND and (not chk or len(outs) != len(chk)):
                    ok = False                           # contract C08
            except Exception:
                ok = False
            if ok and hold and not _exact_on(cand, hold, hold_env):
                ok = False
                st_rec["holdout_rejects"] = st_rec.get("holdout_rejects", 0) + 1
                log(f"    rejected on held-out longer inputs: {show(cand)[:80]}")
            if ok and not _self_extrapolates(cand, chk, chk_env, td.k):
                ok = False
                st_rec["self_check_rejects"] = st_rec.get("self_check_rejects", 0) + 1
                log(f"    rejected by self-check on longer self-made inputs: {show(cand)[:80]}")
            if ok:
                if unit is not None:
                    ADMIT[unit.name] = "fsm:" + str(_stable_id(str(unit.spec)))
                    LIB_VER[0] += 1
                if ind == "STATE" and REPAIR:
                    _observe_state(rows)
                return cand
            if unit is not None:
                del full_lib[unit.name]; del LIB_CTX[unit.name]
            status = "EXHAUSTED"                          # solved the view but the lift fails the check
        if ind == "STATE" and status.startswith("CERT:"):
            FAIL_CERTS[status] = FAIL_CERTS.get(status, 0) + 1
            certs_here.add(status)
        if status == "BUDGET":
            nxt_slice[key] = slice_ * 4
        else:
            done[key] = status
            st_rec["concluded"][status.split(":")[0]] = st_rec["concluded"].get(status.split(":")[0], 0) + 1
        return None

    def finish(cand, ts, ind, how, src):
        tsj = [list(t) for t in ts]
        st_rec["evidence_level"] = "OBSERVED: training rows + held-out longer inputs" if hold else \
            "OBSERVED: training rows only (no longer inputs to hold out)"
        if INV:                                       # which invented method each step came from, and where it was invented
            used = []
            for t in ts:
                if len(t) == 1:
                    rec_ = METHODS.get(t, {})
                    used.append([t[0], "", "", (rec_.get("from") or ["?"])[0]])
                    continue
                key = t if t in METHODS else ((t[0], "?") if t[0] in ("IN", "UNDO") else
                                              (t[0], ("call", "?", t[1][2])) if (isinstance(t[1], tuple) and len(t[1]) > 2) else t)
                rec_ = METHODS.get(key, {})
                used.append([t[0], _show_safe(t[1]), _show_safe(key[1]), (rec_.get("from") or ["?"])[0]])
            st_rec["methods_used"] = used
        if how == "search":
            for key in ((sig, _abstract(ts), ind), ("*", _abstract(ts), ind)):
                s_, t_, c_ = DISC_STATS.get(key, (0, 0, 0.0))
                DISC_STATS[key] = (s_ + 1, t_ + 1, c_ + st_rec.get("_last", 0.0))
        st_rec.update(status="SOLVED", strategy={"transforms": tsj, "inducer": ind, "found_by": how})
        if src:
            st_rec["transfer_from"] = src
        DISC_MEM.append({"t": ts, "tpl": _abstract(ts), "ind": ind, "sig": sig, "cpu": round(st_rec.get("_last", 0.0), 4),
                         "task_cpu": round(time.process_time() - t0, 4),
                         "task": td.task, "dom": DISC_DOMAIN})
        log(f"  strategy {tsj} -> {ind} ({how})")
        return cand, 1.0, time.process_time() - t0, f"disc:{how}"

    # 1. learned strategies first. Each (template, inducer) is ranked by p / c: p its success rate so far (failures
    # are recorded too) in data of the same shape (signature), shrunk towards its rate in any data; c its mean CPU per
    # try. Only the 12 best are tried before the generic search; failures teach the ranking as much as successes.
    sig = _signature(td, raw)
    st_rec["signature"] = list(sig)
    fp = _fingerprint(td, raw)
    st_rec["fingerprint"] = list(fp)
    FP_NOW[0] = (fp, sig)
    if FAILALLOC and not ALLOC_OFF:
        spent = TASK_CPU.get(td.task, 0.0)
        t_stop, why = _learned_stop(FAIL_REC, fp, spent, DISC_ROUND)
        if t_stop is None:                              # too little experience with this fingerprint: the coarser
            t_stop, why = _learned_stop(FAIL_REC, sig, spent, DISC_ROUND, eps=0.05, nmin=5, key="sig")   # shape, stricter
        if t_stop is not None and t_stop - spent < left - (time.process_time() - t0):
            left = (time.process_time() - t0) + max(0.0, t_stop - spent)
            stop_note = why
    same = sorted(r["task_cpu"] for r in DISC_MEM if r.get("sig") == sig)
    if DISC_LEARN and len(same) >= 5 and not ALLOC_OFF:
        # learned allocation, per data shape: how long solved problems of this shape took decides how long to search
        # before deferring (x4 per round of the fixpoint); a shape seen fewer than 5 times gets the whole budget
        q = same[int(0.9 * (len(same) - 1))]
        allow = max(1.0, 3 * q) * 4 ** max(0, DISC_ROUND - 1)
        spent = time.process_time() - t0
        if allow + spent < left:
            left = allow + spent
            stop_note = f"deferred by learned allocation ({allow:.1f}s; 90% of {len(same)} solved problems of this shape took <= {q:.2f}s)"
    if DISC_LEARN and DISC_MEM:
        exact, srcs = {}, {}
        for r in DISC_MEM:
            exact.setdefault(r["tpl"], []).append(r["t"])
            for ind in INDUCERS:
                srcs.setdefault((r["tpl"], ind), set()).add(r["dom"])
        def stat(key):
            return DISC_STATS.get(key, (0, 0, 0.0))
        cands = []
        un = _unary(full_lib)
        for tpl in exact:
            for ind in INDUCERS:
                s1, t1, _ = stat((sig, tpl, ind))
                s0, t0_, c0 = stat(("*", tpl, ind))
                sx = sum(stat(("*", tpl, i2))[0] for i2 in INDUCERS if i2 != ind)   # same template, other inducer
                p0 = (s0 + 0.05 * sx + 0.1) / (t0_ + 0.05 * sx + 1.0)     # any data: the prior
                p = (s1 + 0.5 * p0) / (t1 + 1.0)       # data of this shape, shrunk to half the prior (untried here: p0/2)
                # cost of trying it: what proposal tries of it actually took; before any, the number of concrete
                # strategies it expands to (a '?' expands to every unary module) times a small unit
                cn, ct = DISC_COST.get((tpl, ind), (0, 0.0))
                n_inst = len(set(map(tuple, exact[tpl]))) + (min(60, len(un) ** sum((len(t) > 1 and t[1] == "?") for t in tpl)) if any((len(t) > 1 and t[1] == "?") for t in tpl) else 0)
                c = (ct / cn) if cn else 0.01 * n_inst
                cands.append((p / (c + 0.01), p, tpl, ind))
        cands.sort(key=lambda v: -v[0])
        if DISC_TRACE:
            log("    ranked: " + "; ".join(f"{list(map(list, tp))}{i_} p={p_:.2f} s={v_:.1f}" for v_, p_, tp, i_ in cands[:6]))
        un = _unary(full_lib)
        for _, p, tpl, ind in cands[:12]:
            if deadline():
                break
            recs = [r["cpu"] for r in DISC_MEM if r["tpl"] == tpl]
            sl = max(DISC_S0, 4 * sorted(recs)[len(recs) // 2])
            inst = list(dict.fromkeys(tuple(t) for t in exact[tpl]))
            holes = [i for i, t in enumerate(tpl) if (len(t) > 1 and t[1] == "?")]
            if holes:
                for fill_ in itertools.islice(itertools.product(un, repeat=len(holes)), 60):
                    ts = list(tpl)
                    for i, c in zip(holes, fill_):
                        ts[i] = (tpl[i][0], c) + tuple(tpl[i][2:])
                    inst.append(tuple(ts))
            ta = time.process_time()
            hit = None
            for ts in dict.fromkeys(inst):
                if any(False if len(t) < 2 else (_max_x(t[1]) >= td.k) if t[0] in ("PREX", "SUFX") else
                       (t[1] != "id" and t[1] not in full_lib) for t in ts) or any(t[2] >= td.k for t in ts if len(t) > 2):
                    continue
                cand = attempt(ts, ind, sl, 0)
                if cand is not None:
                    hit = (cand, ts)
                    break
                if deadline():
                    break
            dt = time.process_time() - ta
            cn, ct = DISC_COST.get((tpl, ind), (0, 0.0))
            DISC_COST[(tpl, ind)] = (cn + 1, ct + dt)
            for key in ((sig, tpl, ind), ("*", tpl, ind)):
                s_, t_, c_ = stat(key)
                DISC_STATS[key] = (s_ + (hit is not None), t_ + 1, c_ + dt)
            if hit is not None:
                st_rec["_counted"] = True
                return finish(hit[0], hit[1], ind, "learned", sorted(srcs[(tpl, ind)]))
    # 1b. AKD learning goal (2026-12-06): a view on which the state learner's necessary conditions hold. Views are cheap
    # (60 probe rows); the learner is not. Breadth-first over the transform vocabulary, shortest depth with any passing
    # view; then the learner on those views only.
    if _VOCAB and GOAL_SEARCH and any(i_ in INDUCERS for i_ in CONTRACT_TARGETS):
        found, frontier, nodes, tg0, acc, unk, cstat = [], [()], 0, time.process_time(), {}, [], {}
        verify = _law_verify(td.task)                      # 1 problem in 5: laws observed, none applied
        g_end = tg0 + 0.5 * max(0.0, left - (tg0 - t0))         # half for finding views, half for the learner
        g_dead = lambda: deadline() or time.process_time() > g_end
        used = {(): ()}                                    # view -> the learned macros it was built with
        for d_ in range(1, DISC_DEPTH + 1):
            nxt = []
            for ts in frontier:
                if g_dead() or nodes > GOAL_NODES:
                    break
                steps = ([(m_, (k_,)) for k_, m_ in enumerate(MACROS)] if META else [])   # learned operators first
                steps += [((t,), ()) for t in _children(td, None, full_lib, ts, 1)]
                for st_ts, mk in steps:
                    nts = ts + st_ts
                    if nts in used:
                        continue
                    if _law_prunes(nts, td.task, verify):
                        continue
                    nodes += 1
                    r_ = probe(nts)
                    if r_ is None:
                        continue
                    used[nts] = used[ts] + mk
                    nxt.append(nts)
                    for ind_ in CONTRACT_TARGETS:
                        if ind_ in INDUCERS:
                            st_ = _contract_ok(ind_, r_)[0]
                            h_ = acc.setdefault(ind_, [0, 0]); h_[0] += st_ == "OK"; h_[1] += 1
                            if st_ == "OK":
                                found.append((nts, ind_))
                            elif st_ != "VIOLATED":              # no evidence: kept, after the rest (C33)
                                unk.append((nts, ind_)); cstat[st_] = cstat.get(st_, 0) + 1
            frontier = nxt
            rate = {i_: h_[0] / h_[1] for i_, h_ in acc.items() if h_[1]}
            if any(rate.get(i_, 1.0) <= 0.1 for _, i_ in found) or g_dead():
                break                                          # a selective contract was met at this depth
        # selectivity orders the attempts, nothing more (C32: rarity is not usefulness): every view that meets a
        # contract stays a candidate; then views whose check could not be completed
        rate = {i_: h_[0] / h_[1] for i_, h_ in acc.items() if h_[1]}
        found = sorted(found, key=lambda f_: rate.get(f_[1], 1.0)) + unk
        st_rec["goal_views"] = {"nodes": nodes, "cpu": round(time.process_time() - tg0, 3),
                                "branching": len(_children(td, None, full_lib, (), 1)), "law_verify": verify,
                                "acceptance": {i_: [h_[0], h_[1]] for i_, h_ in acc.items()},
                                "passing": [[ind_] + [list(map(str, t)) for t in ts] for ts, ind_ in found[:8]]}
        st_rec["goal_views"]["check_status"] = cstat
        for ts, ind_ in found:
            full = materialise(ts)                         # the probe had 60 rows; the learner gets all of them:
            fs_ = _contract_ok(ind_, full)[0] if full is not None else "VIOLATED"   # the contract must hold there too
            if fs_ == "VIOLATED":
                st_rec["goal_views"].setdefault("learner", []).append([ind_, "CONTRACT-VIOLATED-ON-ALL-ROWS"])
                continue
            cand = attempt(ts, ind_, max(0.5, left - (time.process_time() - t0)), 0)
            st_rec["goal_views"].setdefault("learner", []).append([ind_, done.get(_attempt_key(ts, ind_))])
            if cand is not None:
                st_rec["goal_views"]["solved_view"] = [list(map(str, t)) for t in ts]
                st_rec["goal_views"]["macros_used"] = list(used.get(ts, ()))
                if META and len(ts) >= 2 and tuple(ts) not in MACROS:   # the discovered view becomes one operator
                    MACROS.append(tuple(ts))
                    MACRO_LOG.append({"macro": len(MACROS) - 1, "task": td.task, "length": len(ts),
                                      "built_from_macros": list(used.get(ts, ())), "view": [list(map(str, t)) for t in ts]})
                return finish(cand, ts, ind_, "goal", [])
            if deadline():
                break
    # 2. generic search: iterative deepening, doubling slices. With invented methods, a first pass uses the specific
    # methods only (to full depth, one slice per round), then a second pass adds the abstracted ones.
    t_split = time.process_time() + 0.5 * max(0.0, left - (time.process_time() - t0))   # specific methods: half the time
    passes = [((0, 1) if INV else (1,))]
    while passes:
     tiers = passes.pop()
     for tier in tiers:
         frontier = {0: [()]}
         rnd = 0
         verify_g = _law_verify(td.task)
         while not deadline() and not (tier == 0 and time.process_time() > t_split):
             dmax = min(rnd, DISC_DEPTH)
             for d in range(dmax + 1):
                 if d not in frontier:
                     lev = []
                     for ts in frontier[d - 1]:
                         if probe(ts) is None:
                             continue
                         for t in _children(td, None, full_lib, ts, tier):
                             if len(lev) >= DISC_CAP:
                                 cap_hit[0] = True; break
                             if deadline():
                                 break
                             nts = ts + (t,)
                             if _law_prunes(nts, td.task, verify_g):
                                 continue                     # a learned law: this view repeats one reached anyway
                             if probe(nts) is not None:
                                 lev.append(nts)
                     frontier[d] = lev
                 for ts in frontier[d]:
                     for ind in INDUCERS:
                         if deadline() or (tier == 0 and time.process_time() > t_split):
                             break
                         sl = nxt_slice.get((ts, ind), DISC_S0 * (4 ** max(0, rnd - d)))
                         cand = attempt(ts, ind, sl, rnd)
                         if cand is not None:
                             return finish(cand, ts, ind, "search", [])
             open_ = [k for k in nxt_slice if k not in done]
             if rnd >= DISC_DEPTH and (tier == 0 or not open_):
                 break                                      # every strategy up to the depth bound has concluded
             rnd += 1
             if rnd > 12:
                 break
     if REPAIR and INV:                                  # a refusal makes its rule whether or not time is left
         made = _make_repairs(sorted(certs_here), DISC_DOMAIN, full_lib, log)
         if made:
             st_rec["rules_made"] = [list(m_) for m_ in made]
         if made and not deadline():
             passes.append((0,))                          # search again with the new rule
             t_split = time.process_time() + max(0.0, left - (time.process_time() - t0))

    esc_skip = None
    if FAILALLOC and STRUCT:
        # only the fine fingerprint: a structure is often the first of its kind, so a coarse shape full of failures
        # (dev: the hidden-state tasks) must not stop it
        t_e, why_e = _learned_stop(ESC_REC, fp, 0.0, DISC_ROUND, checkpoints=(0.0,))
        if t_e is not None:
            esc_skip = why_e
            st_rec["struct"] = "skipped: " + why_e
    if STRUCT and st_rec.get("status") != "SOLVED" and esc_skip is None:
        got = _struct_escalate(td, full_lib, log, st_rec, chk, chk_env, fit_seen, hold, hold_env)
        if got is not None:
            got = (got[0], got[1], time.process_time() - t0, got[3])   # whole call, not the escalation only
        ESC_REC.append({"fp": fp, "sig": sig, "solved": got is not None, "t": st_rec.get("struct_cpu", 0.0)})
        if got is not None:
            return got
    st_rec["certs"] = sorted(set(st_rec.get("certs", [])) | certs_here)   # why learners refused this problem
    cause = (stop_note or "budget") if deadline() else ("strategy space exhausted to depth %d%s" % (DISC_DEPTH, ", view cap" if cap_hit[0] else ""))
    st_rec.update(status="UNKNOWN", cause=cause)
    return None, 0.0, time.process_time() - t0, "UNKNOWN"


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
    ap.add_argument("--disc", type=int, default=0)
    ap.add_argument("--disc_learn", type=int, default=0)
    ap.add_argument("--streams", default="")
    ap.add_argument("--policy", default="")              # direct | random | human | autonomous (budgeted phases)
    ap.add_argument("--phase_budget", type=float, default=5.0)   # CPU s per problem, shared within a phase
    ap.add_argument("--probe", type=float, default=1.0)
    ap.add_argument("--slice", type=float, default=4.0)
    ap.add_argument("--big", type=float, default=8.0)
    ap.add_argument("--small", type=float, default=2.0)
    ap.add_argument("--reps", type=int, default=2)
    ap.add_argument("--causal", type=int, default=0)     # 1: STATE refuses data that no Mealy machine can produce
    ap.add_argument("--akd", type=int, default=0)        # 1 diagnose by knob experiments, 2 control (budget), 3 oracle
    ap.add_argument("--law", type=int, default=0)         # 1: observed view equivalences become pruning laws
    ap.add_argument("--akd_phase", type=int, default=0)   # 1: the AKD-1 learning pass after every phase (learning cycles)
    ap.add_argument("--akd_pair", type=str, default="")   # task-name prefixes: paired same-state forks with/without knowledge
    ap.add_argument("--akd_ablate", type=int, default=1)
    ap.add_argument("--macro", type=int, default=0)       # 1: discovered views become operators of later discovery
    ap.add_argument("--akd_diag", type=int, default=1)   # AKD-1: run the forked controlled diagnosis
    ap.add_argument("--vocab_rules", type=int, default=1)
    ap.add_argument("--akd_x", type=float, default=10.0) # extra CPU per experiment (control: 4x per problem)
    ap.add_argument("--akd_oracle", type=float, default=120.0)
    ap.add_argument("--memo_cap", type=int, default=0)   # >0: empty caches at a task boundary above this many entries
    ap.add_argument("--det", type=int, default=0)        # 1: deterministic (fixed hash seed, work-clock budgets)
    ap.add_argument("--c16c", type=int, default=1)       # 0 off (control), 1 count, 2 module identities
    ap.add_argument("--defer_keep", type=int, default=0) # 1: the fixpoint does not end while a deferred problem has budget
    ap.add_argument("--delta", type=int, default=0)      # 1: knowledge-delta retries (needs --sound 1)
    ap.add_argument("--sound", type=int, default=0)      # 1: execution contracts of contracts_test.py
    ap.add_argument("--failalloc", type=int, default=0)  # 1: stop and skip by survival estimates from own failures
    ap.add_argument("--nper", type=int, default=0)       # tasks kept per family phase (0: all)
    ap.add_argument("--holdout", type=int, default=0)    # 1: held-out longer training inputs decide acceptance
    ap.add_argument("--struct", type=int, default=0)     # 1: structure synthesis after failure (2: without memory)
    ap.add_argument("--repair", type=int, default=0)     # 1: make repair rules from inducer refusals
    ap.add_argument("--amnesia", default="")             # phase spec prefix: forget every rule-derived thing before it
    ap.add_argument("--inv", type=int, default=0)        # 1: invent methods from solutions; 2: no methods at all          # "ind:S|rep:S|fsm:S": phases solved in this order, one process
    a = ap.parse_args()
    if a.det:
        DET_ENV = {"PYTHONHASHSEED": "0",                  # str hashes are salted per process: set order would differ
                   "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1",   # no worker threads:
                   "MALLOC_ARENA_MAX": "1"}                 # their stacks and malloc arenas made the address space (and so
        import ctypes
        _libc = ctypes.CDLL(None)
        _pers = _libc.personality(0xffffffff)
        if any(os.environ.get(k_) != v_ for k_, v_ in DET_ENV.items()) or not (_pers & 0x0040000):   # MemoryError
            os.environ.update(DET_ENV)                      # under RLIMIT_AS) differ. Address randomization off:
            _libc.personality(_pers | 0x0040000)            # array alignment (SIMD summation order in the neural
            os.execv(sys.executable, [sys.executable] + sys.argv)   # decoder, ties in argmax) is then the same
        try:
            import torch; torch.set_num_threads(1); torch.set_num_interop_threads(1)
        except Exception:
            pass
        if os.environ.get("DET_TRACE_MEM"):               # diagnostic: where do MemoryErrors happen?
            _mon = sys.monitoring
            _mon.use_tool_id(3, "memtrace")
            def _on_raise(code, off, exc):
                if isinstance(exc, MemoryError):
                    MEMERR.append([round(wclock.V[0], 4), code.co_filename.split("/")[-1], code.co_name, code.co_firstlineno])
            _mon.register_callback(3, _mon.events.RAISE, _on_raise)
            _mon.set_events(3, _mon.events.RAISE)
        wclock.on()
    if a.memo_cap:
        MEMO_CAP = a.memo_cap
    lines = []
    def log(s):
        print(s, flush=True); lines.append(s)
    voc = None
    t0 = time.process_time()
    # run with judging inline
    voc = setup()
    if os.environ.get("RLIM_EXTRA_GB"):                 # memory bound measured from here (the framework is mapped)
        vm = int(open("/proc/self/status").read().split("VmSize:")[1].split()[0]) * 1024
        _lim = vm + int(float(os.environ["RLIM_EXTRA_GB"]) * 1e9)
        resource.setrlimit(resource.RLIMIT_AS, (_lim, _lim))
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
    PL2.SEQ_PROVEN_EXIT = bool(a.rep) and not a.sound    # contract C30: the exit is not a proof (library calls
                                                          # can emit tokens absent from the input)
    PL2.UNBIASED_VERIFY = bool(a.unbiased)
    INVENT_CONVERTER = bool(a.convert)
    CODEC_ORDER = bool(a.convert)
    CONCEPTS = bool(a.concepts)
    DISC = bool(a.disc)
    DISC_LEARN = bool(a.disc_learn)
    INV = bool(a.inv)
    REPAIR = bool(a.repair)
    REPAIR_FROM_START = a.repair == 2
    STRUCT = bool(a.struct)
    HOLDOUT = bool(a.holdout)
    FAILALLOC = bool(a.failalloc)
    SOUND = bool(a.sound)
    DELTA = bool(a.delta)
    C16C_MODE = a.c16c
    META = bool(a.macro)
    LAW_MODE = bool(a.law)
    CAUSAL = bool(a.causal)
    DEFER_KEEP = bool(a.defer_keep)
    STRUCT_MEM_ON = a.struct != 2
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
    import indep
    def family_tasks(spec):
        return (indep.make_rep(spec[4:]) if spec.startswith("rep:") else indep.make_fsm(spec[4:]) if spec.startswith("fsm:")
                else indep.make_noise(spec[6:]) if spec.startswith("noise:") else indep.make_del() if spec.startswith("del") else indep.make_fin(spec[4:]) if spec.startswith("fin:")
                else indep.make_rasp() if spec.startswith("rasp")
                else indep.make_wrap(spec.split(":", 1)[1], k=int(spec[4])) if spec.startswith("wrap")
                else indep.make(spec[4:] if spec.startswith("ind:") else spec))
    phases, idesc = [], {}
    if a.streams or a.indep:                             # commit-reveal independent tasks
        for spec in (a.streams.split("|") if a.streams else [a.indep]):
            itasks, d_ = family_tasks(spec)
            if a.nper and ":" in spec:                       # a fixed subset per seeded family (every k-th task);
                                                             # the fixed external sets (del, rasp) stay whole
                keep = list(itasks)[::max(1, len(itasks) // a.nper)][:a.nper]
                itasks = {k_: itasks[k_] for k_ in keep}; d_ = {k_: d_[k_] for k_ in keep}
            if any(k_ in idesc for k_ in itasks):              # same family again (a later round): distinct names
                tag_ = f"@{len(phases)}"
                itasks = {k_ + tag_: v_ for k_, v_ in itasks.items()}; d_ = {k_ + tag_: v_ for k_, v_ in d_.items()}
            TASKS.update(itasks); idesc.update(d_)
            log(f"independent tasks from seed {spec}: " + ", ".join(f"{n}={d}" for n, d in d_.items()))
            nm = list(itasks); random.Random(a.order).shuffle(nm)
            phases.append((spec, nm))
    else:
        nm = a.tasks.split(","); random.Random(a.order).shuffle(nm)
        phases.append(("tasks", nm))
    names = [n for _, nm in phases for n in nm]
    DISC_BASE = set(lib)
    tds = {}
    exprs, solved, rounds = {}, {}, 0
    phase_cpu = {}
    amnesia_log = []
    granted, seen_epoch = set(), [0]
    for phase, pnames in phases:
        DISC_DOMAIN = phase.split(":")[0]
        if a.amnesia and phase.startswith(a.amnesia):
            # control: forget only what the repair rules brought (the rules, what they were made from, the strategies
            # that used them, the selector module); the library and all other experience stay as they are
            gone = [m_ for m_ in METHODS if len(m_) == 1]
            for m_ in gone:
                del METHODS[m_]
            DISC_MEM[:] = [r_ for r_ in DISC_MEM if not any(t_[0] in ("FLAT", "LASTOF") for t_ in r_["t"])]
            for k_ in [k_ for k_ in DISC_STATS if any(t_[0] in ("FLAT", "LASTOF") for t_ in k_[1])]:
                del DISC_STATS[k_]
            for k_ in [k_ for k_ in DISC_COST if any(t_[0] in ("FLAT", "LASTOF") for t_ in k_[0])]:
                del DISC_COST[k_]
            INDUCER_PROPS.clear(); FAIL_CERTS.clear()
            lib.pop("last", None); LIB_CTX.pop("last", None)
            amnesia_log.append({"phase": phase, "forgot_rules": [list(m_) for m_ in gone]})
            log(f"[amnesia before {phase}: forgot {gone}]")
        tph = time.process_time()
        import gc
        for n in pnames:
            try:
                tds[n] = ChainTask(n, n_fit=a.nfit, n_sel=50) if a.nfit else ChainTask(n)
            except MemoryError:                       # free caches (all recomputable) and build the task again
                clear_memos(lib)
                for t_ in PL2.ATAB.values():
                    t_.clear()
                gc.collect()
                tds[n] = ChainTask(n, n_fit=a.nfit, n_sel=50) if a.nfit else ChainTask(n)
        def solve_one(n, rounds):
            log(f"[{phase} round {rounds}] {n} (library {len(lib)}) rss {__import__('resource').getrusage(__import__('resource').RUSAGE_SELF).ru_maxrss // 1024} MB")
            tl0 = time.process_time()
            tr0, c0 = wclock.REAL(), dict(wclock.COUNTS)
            _mem_policy(lib, n, log)
            try:
                e, acc, cpu, how = (solve_disc if DISC else solve_lean7 if a.lean3 and a.rep else solve_lean3 if a.lean3 else solve_lean2 if a.lean2 else solve_lean if a.lean else solve_meta if USE_META else solve)(tds[n], lib, log)
            except MemoryError:
                clear_memos(lib); import gc; gc.collect()
                e, acc, cpu, how = None, 0.0, -1.0, "memory"
                log("  memory limit reached")
            CALIB.append({"task": n, "real": round(wclock.REAL() - tr0, 5), "virtual": round(time.process_time() - tl0, 5),
                          "counts": {k_: v_ - c0.get(k_, 0) for k_, v_ in wclock.COUNTS.items() if v_ != c0.get(k_, 0)}})
            TASK_CPU[n] = TASK_CPU.get(n, 0.0) + (time.process_time() - tl0)     # uniform: whole solve call
            TASK_LIFE[n] = TASK_LIFE.get(n, 0.0) + (time.process_time() - tl0)   # contract C14: never reset
            if DISC and FP_NOW[0] is not None:
                cz = DISC_STATUS.get(n, {}).get("cause") or ""
                early = ("learned stop" in cz or "deferred" in cz) and TASK_CPU[n] < (TASK_BUDGET or 1e9) - 0.5
                FAIL_REC.append({"fp": FP_NOW[0][0], "sig": FP_NOW[0][1], "solved": True if e is not None else (None if early else False),
                                 "t": round(TASK_CPU[n], 4), "task": n})
                FP_NOW[0] = None
            if __import__("os").environ.get("TRACE_MEM"):
                import tracemalloc
                if not tracemalloc.is_tracing():
                    tracemalloc.start(8)
                else:
                    top = tracemalloc.take_snapshot().statistics("filename")[:4]
                    log("  mem: " + "; ".join(f"{t.traceback[0].filename.split('/')[-1]} {t.size // 2**20} MB" for t in top))
            if e is None:
                log(f"  unsolved ({cpu:.1f}s) {how}"); return False
            exprs[n] = e
            if INV and a.inv == 1:
                for m_ in extract_methods(e, lib):
                    if m_ not in METHODS:
                        KNOW_VER[0] += 1
                    rec_ = METHODS.setdefault(m_, {"from": [], "tasks": []})
                    if DISC_DOMAIN not in rec_["from"]:
                        rec_["from"].append(DISC_DOMAIN)
                    rec_["tasks"].append(n)
                for m_ in generalize_methods(DISC_DOMAIN):
                    log(f"  method abstracted: {m_[0]} {show(m_[1]) if isinstance(m_[1], tuple) and m_[1][1] != '?' else m_[1]}")
            solved[n] = {"expr": show(e), "size": size(e), "select": acc, "cpu": round(cpu, 4), "round": rounds,
                         "how": how, "calls": sorted(set(_calls(e))), "expr_json": expr_json(e),
                         "cpu_loop": round(TASK_CPU[n], 4), "phase": phase}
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
                KNOW_VER[0] += 1; LIB_VER[0] += 1
                m._task_alpha = tuple(tds[n].symbols)
                ex = EXPERIENCE.setdefault(exp_key(tds[n]), {})
                for c in solved[n]["calls"]:
                    ex[c] = ex.get(c, 0) + 1
            log(f"  SOLVED round {rounds} cpu {cpu:.1f}s calls {solved[n]['calls']}")
            json.dump({"partial": True, "solved": solved}, open(f"results/CHAIN/partial_admit{a.admit}_order{a.order}{a.tag}.json", "w"), indent=1)
            return True

        FALLBACK = False
        rounds = 0
        if a.policy:
            _schedule(a, phase, pnames, solve_one, solved, tasks_desc_all=(idesc if a.policy == "human" else None), log=log)
        while not a.policy:
            rounds += 1; new = 0
            DISC_ROUND = rounds
            if REPAIR and RULE_EPOCH[0] > seen_epoch[0]:
                for n_ in pnames:
                    if n_ not in solved and n_ not in granted and DISC_STATUS.get(n_, {}).get("status") != "IMPOSSIBLE":
                        granted.add(n_)
                        if DELTA:                        # a bounded increment for what the rule made possible
                            TASK_CPU[n_] = min(TASK_CPU.get(n_, 0.0), max(0.0, (TASK_BUDGET or 20.0) - DELTA_BUDGET))
                        else:
                            TASK_CPU[n_] = 0.0
                        log(f"  fresh budget for {n_} (new rule since it was last tried)")
                seen_epoch[0] = RULE_EPOCH[0]
            for n in pnames:
                if n in solved or DISC_STATUS.get(n, {}).get("status") == "IMPOSSIBLE":
                    continue
                if solve_one(n, rounds):
                    new += 1
            if a.lean3 and not DISC and new == 0 and not FALLBACK and len([n for n in pnames if n in solved]) < len(pnames):
                FALLBACK = True                               # one more sweep without OBSERVED pruning
                log("[fallback sweep: OBSERVED pruning off]")
                continue
            if DEFER_KEEP and new == 0 and a.admit and rounds < 12 and any(
                    n_ not in solved and str(DISC_STATUS.get(n_, {}).get("cause", "")).startswith("deferred")
                    and TASK_CPU.get(n_, 0.0) < (TASK_BUDGET or 20.0) - 0.05 for n_ in pnames):
                log("  [deferred problems still have budget: one more round]")
                continue                                       # a deferral is a postponement, not an abandonment
            if (new == 0 and not (REPAIR and RULE_EPOCH[0] > seen_epoch[0])) or not a.admit:
                break
        if a.akd == 4 and a.akd_phase and not a.policy:   # a learning cycle after every phase
            _akd1(a, pnames, solve_one, solved, log, {n: phase.split(":")[0] for n in pnames}, lib)
        phase_cpu[phase] = round(time.process_time() - tph, 3)
    if a.akd == 4 and not a.akd_phase and not a.policy and phases:
        tak = time.process_time()
        _akd1(a, [n for _, nm in phases for n in nm], solve_one, solved, log,
              {n: ph.split(":")[0] for ph, nm in phases for n in nm}, lib)
        phase_cpu["akd"] = round(time.process_time() - tak, 3)
    elif a.akd and a.akd != 4 and not a.policy and phases:  # after the whole curriculum: the engine studies its failures
        tak = time.process_time()                          # (the same base run for every AKD mode)
        _akd(a, "end", [n for _, nm in phases for n in nm], solve_one, solved, log,
             dom={n: ph.split(":")[0] for ph, nm in phases for n in nm})
        phase_cpu["akd"] = round(time.process_time() - tak, 3)
    if amnesia_log and "last" not in lib and any("last" in s_["calls"] for s_ in solved.values()):
        lib["last"] = _LastModule(); LIB_CTX["last"] = lib["last"]     # programs solved before the amnesia still call it
    for n in solved:
        try:
            solved[n]["judge"] = judge(tds[n], exprs[n], lib)
        except MemoryError:                                 # free caches (recomputable) and judge once more
            clear_memos(lib)
            for t_ in PL2.ATAB.values():
                t_.clear()
            import gc; gc.collect()
            try:
                solved[n]["judge"] = judge(tds[n], exprs[n], lib)
            except MemoryError:
                solved[n]["judge"] = {"memory": 0.0}        # counted as not judged correct
        log(f"judge {n}: {solved[n]['judge']}")
    res = {"admit": a.admit, "order": a.order, "order_names": names, "rounds": rounds, "solved": solved,
           "unsolved": [n for n in names if n not in solved], "cpu_total": round(time.process_time() - t0, 1),
           "task_cpu": {n: round(v, 4) for n, v in (TASK_LIFE if SOUND else TASK_CPU).items()},
           "task_cpu_sum": round(sum((TASK_LIFE if SOUND else TASK_CPU).values()), 4),
           "schedule": SCHEDULE_LOG, "akd": AKD_LOG,
           "wclock": {"det": bool(a.det), "virtual_s": round(wclock.V[0], 3), "real_cpu_s": round(wclock.REAL(), 3),
                      "counts": wclock.COUNTS, "weights": wclock.W, "watchdog": WATCHDOG}, "calib": CALIB, "memo_log": MEMO_LOG, "memerr": MEMERR, "macros": MACRO_LOG,
           "laws": [{"p": [list(map(str, t)) for t in p], "q": [list(map(str, t)) for t in q], "tasks": sorted(L["tasks"]),
                     "refuted": L["refuted"], "uses": L["uses"], "verified": L.get("verified")} for (p, q), L in LAWS.items()], "law_stats": LAW_STATS,
           "attempts_total": sum(r_.get("attempts", 0) for r_ in DISC_STATUS.values()),
           "task_cpu_budget_ledger": {n: round(v, 4) for n, v in TASK_CPU.items()},
           "tasks_desc": idesc,
           "concept_units": {n_: m_.spec for n_, m_ in LIB_CTX.items() if getattr(m_, "kind", "") == "fsm"},
           "phases": [[p, nm] for p, nm in phases], "phase_cpu": phase_cpu,
           "methods": [{"method": [m_[0], _show_safe(m_[1]) if len(m_) > 1 else ""], **r_} for m_, r_ in METHODS.items()],
           "fail_records": [dict(r_, fp=list(r_["fp"]), sig=list(r_["sig"])) for r_ in FAIL_REC],
           "esc_records": [dict(r_, fp=list(r_["fp"]), sig=list(r_["sig"])) for r_ in ESC_REC],
           "struct_memory": [{k_: (repr(v_) if k_ == "program" else v_) for k_, v_ in r_.items()} for r_ in STRUCT_MEM],
           "inducer_props": INDUCER_PROPS, "fail_certs": FAIL_CERTS, "amnesia": amnesia_log,
           "disc_status": {n_: {k_: v_ for k_, v_ in r_.items() if not k_.startswith("_")} for n_, r_ in DISC_STATUS.items()},
           "disc_memory": [dict(r_, t=[list(t_) for t_ in r_["t"]], tpl=[list(t_) for t_ in r_["tpl"]], sig=list(r_["sig"])) for r_ in DISC_MEM]}
    tag = f"chain_admit{a.admit}_order{a.order}_n{len(names)}_top{a.top}_contract{a.contracts}" + (f"_{a.tag}" if a.tag else "")
    json.dump(res, open(f"results/CHAIN/{tag}.json", "w"), indent=1)
    open(f"results/CHAIN/{tag}.log", "w").write("\n".join(lines))
    print(json.dumps({k: v for k, v in res.items() if k != "solved"}), flush=True)
