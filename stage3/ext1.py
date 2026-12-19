"""EXT-1: automatic composition of discovered procedures (stage3/DESIGN.md 14.2, decision tree 14.3; 14.5 takes
precedence).  No training, CPU only.  Raw data: results/EXT-1/.

Library (14.2): the TF-0 decimal modules add, copy, mul1, prefix_sum, reverse (routing + H' key S + T_S over the full
TF-0 training set) and the five EXT-0 solved tasks (adopted configuration: routing, full key, register).  Every module
is pure data (results/EXT-1/modules/<name>.json): call format, routing table, key components, rule table (token
strings), optional register (x_t alphabet + transitions), optional rstrip token.  A module call m(X1..Xk) builds m's
own prompt (`[<bos>] X1 op X2 ... =`), decodes greedily until <eos> with a numba decoder that computes exactly the
ext0 key semantics (masked reads at t and t-1, segment bits, seek failures, register), and fails (the whole example is
wrong) on a key not in the table.
Language (11.2, unchanged): values are token sequences and lists of them; combinators split, tokens, rev_list, fold,
map, concat, const, rstrip (+ module calls).  The task input is the prompt without <bos> and '=' (x) and, when the
task has a constant number k >= 2 of op-separated data segments, the segments X1..Xk (recorded choice).
W (14.2): rstrip(F, c), F = a structure (routing, key components [, register]) whose table is refit on the fit set to
z = y + c* up to width l (+ <eos>); l in {L_i, max L_i, max L_i + 1, sum L_i, sum L_i + 1}; c a data symbol.
C (14.2): typed bottom-up enumeration by size with observational equivalence (body <= 8 nodes, total <= 14; token
parameters of const / rstrip / split are not nodes, 14.5-2).
Adoption by the select set only (example exact >= 0.999, 14.5-1); judgment after all passes.

  python stage3/ext1.py build-module --name NAME          (one module, in its own task setup)
  python stage3/ext1.py check-ab | check-c | check-d
  python stage3/ext1.py run --arm control|library          (resumable)
  python stage3/ext1.py judge | report
"""
from __future__ import annotations
import argparse
import itertools
import json
import os
import pathlib
import random
import subprocess
import sys
import time
import wclock

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
for p in (str(ROOT / "stage1"), str(ROOT / "stage2"), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)
sys.path.remove(str(HERE))
sys.path.insert(0, str(HERE))

import numpy as np                                                   # noqa: E402
import numba                                                         # noqa: E402

OUT = pathlib.Path(os.environ.get("EXT1_OUT", HERE / "results" / "EXT-1"))
SCRATCH = pathlib.Path(os.environ.get("EXT1_CACHE", "/tmp/claude-0/-home-user-NEUMANN/"
                                      "87d05f95-27a9-535f-9293-4221906025b2/scratchpad/ext1_cache"))
EMPTY_S, DEAD_S = "∅", "†"
TF0_MODULES = {"add": "addition", "copy": "copy", "mul1": "mul1", "prefix_sum": "prefix_sum", "reverse": "reverse"}
EXT0_MODULES = ("parity_check", "cycle_navigation", "missing_duplicate_string", "even_pairs", "reverse_string")
TASKS = ("binary_addition", "binary_multiplication", "bucket_sort", "compute_sqrt", "duplicate_string",
         "modular_arithmetic", "modular_arithmetic_brackets", "odds_first", "solve_equation", "stack_manipulation")
ADOPT, PASS = 0.999, 0.90
BODY_MAX, TOTAL_MAX = 8, 14
CAP_TASK_PASS = 12 * 3600
CAP_TOTAL = 72 * 3600


# ================================================================ module data (built in the module's own setup)
def module_format(prompts, tok_kind):
    """call format from the module task's training prompts: <bos> flag, op token, arity (constant op-separated data
    segment count, else 1 = the whole input)"""
    bos = all(p[0] == "<bos>" for p in prompts)
    from collections import Counter
    cnt, ops = Counter(), {}
    for p in prompts:
        body = p[1:-1] if bos else p[:-1]
        o = [t for t in body if tok_kind.get(t) == "op"]
        cnt[len(o) + 1] += 1
        ops.setdefault(len(o) + 1, set()).update(o)
    arity = cnt.most_common(1)[0][0]           # modal segment count (length 1-2 degenerate prompts may differ)
    op = sorted(ops[arity])[0] if (arity >= 2 and len(ops[arity]) == 1) else None
    if arity >= 2 and op is None:
        arity = 1
    return {"bos": bos, "op": op, "arity": arity, "rule": "modal op-separated segment count of the training prompts"}


def cmd_build_module(a):
    import ext0
    import tasks as T
    name = a.name
    d = OUT / "modules"
    d.mkdir(parents=True, exist_ok=True)
    if name in TF0_MODULES:
        task = TF0_MODULES[name]
        tok = ext0.setup(task)
        tf = json.loads((HERE / "results" / "TF-0" / task / "final.json").read_text())
        routing = tf["selected"]["routing"]
        S = tf["Hprime"]["S"]["config"].split()
        names = ["x_t"] + ["h%d@t%s:masked" % (h, s) for h in range(len(routing)) for s in ("", "-1")]
        cols = [names.index(s) for s in S]
        reg = None
        source = "TF-0 (stage3/results/TF-0/%s: selected routing, H' S)" % task
        expected_table = tf["Hprime"]["S"]["T_S_size"]
    else:
        task = name
        tok = ext0.setup(task)
        ctl = json.loads((HERE / "results" / "EXT-0" / "control" / ("%s.json" % task)).read_text())
        cfg = ctl["adopted"]["cfg"]
        routing = cfg.get("routing", [])
        reg = cfg.get("reg")
        cols = list(range(1 + 2 * len(routing) + (1 if reg else 0)))
        source = "EXT-0 control adopted (stage %s)" % ctl["adopted"]["stage"]
        expected_table = None
    train = __import__("tf0").training(task, 100000)
    D = ext0.Data([(p, a_) for p, a_, _ in train], tok)
    cfg = {"moves": 10, "routing": routing}
    if reg:
        cfg["reg"] = reg
    # rows restricted to S: rebuild the majority table on the selected columns
    R = ext0.rows(D, cfg, {})[:, cols]
    u, inv = np.unique(R, axis=0, return_inverse=True)
    inv = inv.reshape(-1).astype(np.int64)
    yv, yd = np.unique(D.y, return_inverse=True)
    ny = len(yv)
    uu, ii = np.unique(inv * ny + yd, return_inverse=True)
    c = np.bincount(ii.reshape(-1), weights=D.sw)
    k, yy = uu // ny, uu % ny
    order = np.lexsort((yy, -c, k))
    k, yy = k[order], yy[order]
    first = np.ones(len(k), dtype=bool)
    first[1:] = k[1:] != k[:-1]
    out = np.full(len(u), -1, dtype=np.int64)
    out[k[first]] = yv[yy[first]]
    ncol_reg = (len(cols) - 1) if reg else None

    def sval(v, j):
        if reg and j == ncol_reg:
            return DEAD_S if v == ext0.DEAD else "q%d" % int(v)
        if v == ext0.EMPTY:
            return EMPTY_S
        return T.VOCAB[int(v)]
    full_names = ["x"] + ["r%d_%d" % (h, l) for h in range(len(routing)) for l in (0, 1)] + (["reg"] if reg else [])
    comps = [full_names[c_] for c_ in cols]
    kind = {t: k_ for t, k_ in __import__("e_tasks").kind_of_token(task).items()} if task in \
        __import__("e_tasks").SUITE else {t: ("op" if t in ("+", "*", "-", "^") else ("=" if t == "=" else
                                                                                 ("digit" if t in T.DIGITS else "other")))
                                          for t in T.VOCAB}
    fmt = module_format([[T.VOCAB[i] for i in p] for p, _, _ in train[:5000]], kind)
    mod = {"name": name, "task": task, "source": source, "format": fmt, "routing": routing, "comps": comps,
           "reg": ({"alphabet": [T.VOCAB[int(r[0])] for r in reg["alphabet"]], "trans": reg["trans"]} if reg else None),
           "table": {"keys": [[sval(v, j) for j, v in enumerate(row)] for row in u.tolist()],
                     "out": [T.VOCAB[int(o)] for o in out.tolist()]},
           "rstrip": None, "table_size": int(len(u)), "expected_table_size": expected_table,
           "training": "tf0.training(%r, 100000) (full training set)" % task}
    (d / ("%s.json" % name)).write_text(json.dumps(mod))
    print(name, fmt, comps, len(u), expected_table, flush=True)


# ================================================================ decoder (numba)
@numba.njit(cache=True)
def _move(m, h, t, X, G, SEPC, xt):
    """one head move (ext0._walk semantics); returns (new h, fail)"""
    if m == 0:
        return h, 0
    if m == 1:
        return min(h + 1, t), 0
    if m == 2:
        return max(h - 1, 0), 0
    if m == 3:
        for p in range(h + 1, t + 1):
            if SEPC[X[p]]:
                return p, 0
        return h, 0
    if m == 4:
        return 0, 0
    if m == 5:
        for p in range(h, t):
            if X[p] == xt:
                return p + 1, 0
        return h, 0
    if m == 6:
        return min(h + 2, t), 0
    if m == 7:
        return max(h - 2, 0), 0
    if m == 8:
        for p in range(h + 1, t + 1):
            if X[p] == xt and G[p] == G[h]:
                return p, 0
        return h, 1
    for p in range(h - 1, -1, -1):
        if X[p] == xt and G[p] == G[h]:
            return p, 0
    return h, 1


@numba.njit(cache=True)
def decode_kernel(BUF, PLEN, max_new, CLS, SEPC, SEPG, cols, ckind, chead, clag, SYM, TRANS, use_reg, KEYS, OUTS,
                  eq_id, bar_id, eos_id, base, OUTLEN, STATUS):
    n, Lmax = BUF.shape
    K = cols.shape[0]
    P = np.zeros((K, Lmax), dtype=np.int64)
    F = np.zeros((K, Lmax), dtype=np.int64)
    G = np.zeros(Lmax, dtype=np.int64)
    for i in range(n):
        X = BUF[i]
        plen = PLEN[i]
        h = np.zeros(K, dtype=np.int64)
        q = 0
        first_end = -1
        t0 = -1
        status = 0
        t = 0
        L = plen
        while True:
            tok = X[t]
            G[t] = (G[t - 1] if t > 0 else 0) + SEPG[tok]
            if first_end < 0:
                c = CLS[tok]
                if tok == eq_id or tok == bar_id:
                    first_end = t
            else:
                c = 5
            if t0 < 0 and tok == eq_id:
                t0 = t
            for k in range(K):
                nh, f = _move(cols[k, c], h[k], t, X, G, SEPC, tok)
                h[k] = nh
                P[k, t] = nh
                F[k, t] = f
            if use_reg:
                if q >= 0:
                    s = SYM[tok]
                    q = TRANS[q, s] if s >= 0 else -2
                    if q < 0:
                        q = -2
            if t >= plen - 1:
                key = 0
                for j in range(ckind.shape[0]):
                    kd = ckind[j]
                    if kd == 0:
                        v = tok + 3
                    elif kd == 1:
                        tt = t - clag[j]
                        hh = chead[j]
                        if tt < 0:
                            v = 1
                        else:
                            p = P[hh, tt]
                            if G[p] == G[P[hh, t0]] and F[hh, tt] == 0:
                                v = X[p] + 3
                            else:
                                v = 1
                    else:
                        v = 2 if q < 0 else base - 70 + q
                    key = key * base + v
                lo = np.searchsorted(KEYS, key)
                if lo >= KEYS.shape[0] or KEYS[lo] != key:
                    status = 1
                    break
                y = OUTS[lo]
                if t + 1 >= Lmax or (t + 1 - plen) >= max_new:
                    status = 2
                    break
                X[t + 1] = y
                L = t + 2
                if y == eos_id:
                    break
            t += 1
            if t >= L:
                status = 3
                break
        OUTLEN[i] = L
        STATUS[i] = status


class Vocab:
    def __init__(self):
        import tasks as T
        import ext0
        self.T = T
        self.tok = ext0.TokInfo()
        self.V = len(T.VOCAB)
        self.base = self.V + 3 + 70
        self.CLS = self.tok.cls.astype(np.int64)
        self.SEPC = self.tok.sepc.astype(np.bool_)
        self.SEPG = self.tok.sepg.astype(np.int64)


class Module:
    """a library module (pure data) loaded into the current vocabulary"""

    def __init__(self, data, voc):
        self.data, self.voc = data, voc
        self.name = data["name"]
        T = voc.T
        self.fmt = data["format"]
        self.arity = self.fmt["arity"]
        self.kind = data.get("kind", "table")
        self.rstrip_tok = data.get("rstrip")
        self.memo = {}
        if self.kind == "expr":
            self.expr = to_expr(data["expr"])
            self.inputs = data["inputs"]
            return
        rt = data["routing"]
        self.cols = np.array(rt, dtype=np.int64).reshape(-1, 7)
        ck, chh, cl = [], [], []
        for c in data["comps"]:
            if c == "x":
                ck.append(0); chh.append(0); cl.append(0)                      # noqa: E702
            elif c == "reg":
                ck.append(2); chh.append(0); cl.append(0)                      # noqa: E702
            else:
                h, l_ = c[1:].split("_")
                ck.append(1); chh.append(int(h)); cl.append(int(l_))           # noqa: E702
        self.ckind, self.chead, self.clag = (np.array(v, dtype=np.int64) for v in (ck, chh, cl))
        reg = data.get("reg")
        self.use_reg = reg is not None
        self.SYM = np.full(voc.V, -1, dtype=np.int64)
        if reg:
            for i, s in enumerate(reg["alphabet"]):
                if s in T.TOK:
                    self.SYM[T.TOK[s]] = i
            self.TRANS = np.array(reg["trans"], dtype=np.int64)
        else:
            self.TRANS = np.zeros((1, 1), dtype=np.int64)
        keys, outs = [], []
        for row, o in zip(data["table"]["keys"], data["table"]["out"]):
            if o not in T.TOK:
                continue
            k = 0
            ok = True
            for j, v in enumerate(row):
                if v == EMPTY_S:
                    c_ = 1
                elif v == DEAD_S:
                    c_ = 2
                elif data["comps"][j] == "reg":
                    c_ = voc.base - 70 + int(v[1:])
                elif v in T.TOK:
                    c_ = T.TOK[v] + 3
                else:
                    ok = False
                    break
                k = k * voc.base + c_
            if ok:
                keys.append(k)
                outs.append(T.TOK[o])
        order = np.argsort(np.array(keys, dtype=np.int64), kind="stable")
        self.KEYS = np.array(keys, dtype=np.int64)[order]
        self.OUTS = np.array(outs, dtype=np.int64)[order]

    def prompt(self, args):
        f = self.fmt
        p = ["<bos>"] if f["bos"] else []
        for j, a in enumerate(args):
            if j:
                p.append(f["op"])
            p += list(a)
        return p + ["="]

    def call_many(self, arg_list):
        """[(seq, ...)] -> [tuple of str or None]"""
        wclock.tick("call_row", len(arg_list))
        wclock.tick("call_tok", sum(len(a[0]) if a and isinstance(a[0], (tuple, list, str)) else 1 for a in arg_list))
        todo = [a for a in dict.fromkeys(arg_list) if a not in self.memo]
        if todo:
            if self.kind == "expr":
                vals = eval_expr(self.expr, [env_of(a, self.fmt) for a in todo], LIB_CTX)
                for a, v in zip(todo, vals):
                    self.memo[a] = v
            else:
                # decode in length-sorted chunks so one long input does not pad every row (memory, 2026-12-05);
                # each prompt is decoded exactly as before
                prompts = [self.prompt(a) for a in todo]
                order = sorted(range(len(todo)), key=lambda k: len(prompts[k]))
                res = [None] * len(todo)
                i = 0
                while i < len(order):
                    L = 3 * len(prompts[order[i]]) + 10
                    j = i + 1                    # exact length groups: each prompt gets its own output limit
                    while j < len(order) and len(prompts[order[j]]) == len(prompts[order[i]]) and (j - i + 1) * L <= 4_000_000:
                        j += 1
                    chunk = order[i:j]
                    for k, r in zip(chunk, self.decode([prompts[k] for k in chunk])):
                        res[k] = r
                    i = j
                for a, r in zip(todo, res):
                    if r is not None and self.rstrip_tok is not None:
                        r = rstrip_(r, self.rstrip_tok)
                    self.memo[a] = r
        return [self.memo[a] for a in arg_list]

    def decode(self, prompts, max_new=None):
        wclock.tick("decode")
        T, voc = self.voc.T, self.voc
        ids, ok = [], []
        TOK = T.TOK
        eq = [TOK["="]]
        for p in prompts:
            try:
                ids.append([TOK[t] for t in p])
                ok.append(True)
            except KeyError:
                ids.append(eq)
                ok.append(False)
        mx = max_new or (2 * max(len(p) for p in ids) + 8)
        Lmax = max(len(p) for p in ids) + mx + 2
        BUF = np.full((len(ids), Lmax), T.PAD, dtype=np.int64)
        for i, p in enumerate(ids):
            BUF[i, :len(p)] = p
        PLEN = np.array([len(p) for p in ids], dtype=np.int64)
        OL = np.zeros(len(ids), dtype=np.int64)
        ST = np.zeros(len(ids), dtype=np.int64)
        decode_kernel(BUF, PLEN, mx, voc.CLS, voc.SEPC, voc.SEPG, self.cols, self.ckind, self.chead, self.clag,
                      self.SYM, self.TRANS, self.use_reg, self.KEYS, self.OUTS, T.TOK["="], T.TOK["|"], T.EOS,
                      voc.base, OL, ST)
        out = []
        VOC_ = T.VOCAB
        pl, ol, st = PLEN.tolist(), OL.tolist(), ST.tolist()     # only the output span of each row becomes Python
        eos = T.EOS                                               # objects (2026-12-07: the whole buffer as lists
        for i in range(len(ids)):                                 # cost ~36 bytes per cell, 4.5x the buffer itself)
            if not ok[i] or st[i] != 0 or ol[i] < 1 or int(BUF[i, ol[i] - 1]) != eos:
                out.append(None)
            else:
                out.append(tuple([VOC_[v] for v in BUF[i, pl[i]:ol[i] - 1].tolist()]))
        return out


def env_of(args, fmt):
    """call arguments -> an expression environment: x = the joined input (op between segments), X = the segments"""
    x = []
    for j, a in enumerate(args):
        if j:
            x.append(fmt["op"])
        x += list(a)
    return {"x": tuple(x), "X": tuple(tuple(a) for a in args), "acc": None, "e": None}


# ================================================================ language (11.2) on tuples of str
def split_(seq, sep):
    out, cur = [], []
    for t in seq:
        if t == sep:
            out.append(tuple(cur))
            cur = []
        else:
            cur.append(t)
    out.append(tuple(cur))
    return tuple(out)


def tokens_(seq):
    return tuple((t,) for t in seq)


def rev_list_(lst):
    return tuple(reversed(lst))


def concat_(a, b):
    return tuple(a) + tuple(b)


def rstrip_(seq, tok):
    s = list(seq)
    while len(s) > 1 and s[-1] == tok:
        s.pop()
    return tuple(s)


LIB_CTX = {}


# expressions: nested tuples
#   ('x',) ('X', i) ('acc',) ('e',) ('const', tok) ('concat', a, b) ('rstrip', a, tok) ('call', name, a1, ..)
#   ('fold', body, init, lst) ('split', a, sep) ('tokens', a) ('rev', l) ('map', body, l)
def to_expr(j):
    if isinstance(j, (list, tuple)):
        return tuple(to_expr(v) for v in j)
    return j


def size(e):
    op = e[0]
    if op in ("x", "X", "acc", "e", "const"):
        return 1
    if op in ("rstrip", "split"):
        return 1 + size(e[1])
    if op in ("tokens", "rev"):
        return 1 + size(e[1])
    if op == "concat":
        return 1 + size(e[1]) + size(e[2])
    if op == "call":
        return 1 + sum(size(a) for a in e[2:])
    if op == "fold":
        return 1 + size(e[1]) + size(e[2]) + size(e[3])
    if op == "map":
        return 1 + size(e[1]) + size(e[2])
    raise ValueError(op)


def show(e):
    op = e[0]
    if op == "x":
        return "x"
    if op == "X":
        return "X%d" % (e[1] + 1)
    if op in ("acc", "e"):
        return op
    if op == "const":
        return 'const("%s")' % e[1]
    if op == "rstrip":
        return 'rstrip(%s, "%s")' % (show(e[1]), e[2])
    if op == "split":
        return 'split(%s, "%s")' % (show(e[1]), e[2])
    if op in ("tokens", "rev"):
        return "%s(%s)" % ("tokens" if op == "tokens" else "rev_list", show(e[1]))
    if op == "concat":
        return "concat(%s, %s)" % (show(e[1]), show(e[2]))
    if op == "call":
        return "%s(%s)" % (e[1], ", ".join(show(a) for a in e[2:]))
    if op == "fold":
        return "fold(λacc,e. %s, %s, %s)" % (show(e[1]), show(e[2]), show(e[3]))
    if op == "map":
        return "map(λe. %s, %s)" % (show(e[1]), show(e[2]))
    raise ValueError(op)


def eval_expr(e, envs, ctx):
    """batched evaluation over environments (dicts x, X, acc, e); None = failure (propagates)"""
    op = e[0]
    n = len(envs)
    if op == "x":
        return [v["x"] for v in envs]
    if op == "X":
        i = e[1]
        return [v["X"][i] if i < len(v["X"]) else None for v in envs]
    if op in ("acc", "e"):
        return [v[op] for v in envs]
    if op == "const":
        return [(e[1],)] * n
    if op == "rstrip":
        return [None if a is None else rstrip_(a, e[2]) for a in eval_expr(e[1], envs, ctx)]
    if op == "split":
        return [None if a is None else split_(a, e[2]) for a in eval_expr(e[1], envs, ctx)]
    if op == "tokens":
        return [None if a is None else tokens_(a) for a in eval_expr(e[1], envs, ctx)]
    if op == "rev":
        return [None if a is None else rev_list_(a) for a in eval_expr(e[1], envs, ctx)]
    if op == "concat":
        A, B = eval_expr(e[1], envs, ctx), eval_expr(e[2], envs, ctx)
        return [None if a is None or b is None else a + b for a, b in zip(A, B)]
    if op == "call":
        m = ctx[e[1]]
        args = [eval_expr(a, envs, ctx) for a in e[2:]]
        idx = [i for i in range(n) if all(a[i] is not None for a in args)]
        out = [None] * n
        if idx:
            res = m.call_many([tuple(a[i] for a in args) for i in idx])
            for i, r in zip(idx, res):
                out[i] = r
        return out
    if op == "fold":
        acc = list(eval_expr(e[2], envs, ctx))
        L = eval_expr(e[3], envs, ctx)
        for i in range(n):
            if L[i] is None:
                acc[i] = None
        j = 0
        while True:
            idx = [i for i in range(n) if acc[i] is not None and L[i] is not None and j < len(L[i])]
            if not idx:
                break
            sub = [dict(envs[i], acc=acc[i], e=L[i][j]) for i in idx]
            r = eval_expr(e[1], sub, ctx)
            for i, v in zip(idx, r):
                acc[i] = v
            j += 1
        return acc
    if op == "map":
        L = eval_expr(e[2], envs, ctx)
        out = [None if L[i] is None else [] for i in range(n)]
        j = 0
        while True:
            idx = [i for i in range(n) if out[i] is not None and j < len(L[i])]
            if not idx:
                break
            sub = [dict(envs[i], e=L[i][j]) for i in idx]
            r = eval_expr(e[1], sub, ctx)
            for i, v in zip(idx, r):
                if v is None:
                    out[i] = None
                else:
                    out[i].append(v)
            j += 1
        return [None if o is None else tuple(o) for o in out]
    raise ValueError(op)


# ================================================================ task data for programs
def segments(seq, kind):
    """op-separated data segments of an input (kind: token -> 3-E0 kind)"""
    out, cur = [], []
    for t in seq:
        if kind.get(t) == "op":
            out.append(tuple(cur))
            cur = []
        else:
            cur.append(t)
    out.append(tuple(cur))
    return tuple(out)


def env_of_prompt(prompt, kind, k):
    """task prompt (strings) -> environment: x = prompt without <bos> and '=', X = its k segments (k >= 2) or ()"""
    body = list(prompt)
    if body and body[0] == "<bos>":
        body = body[1:]
    if body and body[-1] == "=":
        body = body[:-1]
    x = tuple(body)
    X = segments(x, kind) if k >= 2 else ()
    if k >= 2 and len(X) != k:
        X = ()
    return {"x": x, "X": X, "acc": None, "e": None}


# ================================================================ setup and library loading
def setup():
    import ext0
    import torch
    torch.set_num_threads(1)
    import e0
    e0.install()
    return Vocab()


def load_modules(voc, names):
    ctx = {}
    for nm in names:
        data = json.loads((OUT / "modules" / ("%s.json" % nm)).read_text())
        ctx[nm] = Module(data, voc)
    LIB_CTX.clear()
    LIB_CTX.update(ctx)
    return ctx


def ensure_modules():
    for nm in list(TF0_MODULES) + list(EXT0_MODULES):
        if not (OUT / "modules" / ("%s.json" % nm)).exists():
            subprocess.check_call([sys.executable, str(HERE / "ext1.py"), "build-module", "--name", nm])


# ================================================================ checks (14.3-1 a, b)
def cmd_check_ab(a):
    import recomb as RC
    import l2b_r
    import tasks as T
    ensure_modules()
    voc = setup()
    d = OUT / "checks"
    d.mkdir(parents=True, exist_ok=True)
    res = {}
    # (a) combinators vs the reference implementation (stage3/recomb.py), 1,000 random sequences each
    rng = random.Random("EXT-1:check-a")
    alph = ["0", "1", "2", "+", "*"]

    def rseq():
        return tuple(rng.choice(alph) for _ in range(rng.randint(0, 12)))

    def drive(gen):
        try:
            v = gen.send(None)
            while True:
                v = gen.send(("r",) + tuple(v[1][0]))          # a stand-in module: returns 'r' + first arg
        except StopIteration as e:
            return e.value
    ok = {}
    for nm in ("split", "tokens", "rev_list", "concat", "const", "rstrip", "fold", "map"):
        good = 0
        for _ in range(1000):
            s1, s2 = rseq(), rseq()
            tk = rng.choice(alph)
            if nm == "split":
                g = good + (split_(s1, tk) == tuple(tuple(x) for x in RC.split(list(s1), tk)))
            elif nm == "tokens":
                g = good + (tokens_(s1) == tuple(tuple(x) for x in RC.tokens(list(s1))))
            elif nm == "rev_list":
                L = split_(s1, "+")
                g = good + (rev_list_(L) == tuple(tuple(x) for x in RC.rev_list([list(x) for x in L])))
            elif nm == "concat":
                g = good + (concat_(s1, s2) == tuple(RC.concat(list(s1), list(s2))))
            elif nm == "const":
                g = good + (eval_expr(("const", tk), [{}], {})[0] == tuple(RC.const(tk)))
            elif nm == "rstrip":
                g = good + (rstrip_(s1, tk) == tuple(RC.rstrip(list(s1), tk)))
            elif nm == "fold":
                env = {"x": s1, "X": (), "acc": None, "e": None}
                body = ("concat", ("acc",), ("rstrip", ("e",), "0"))
                mine = eval_expr(("fold", body, ("const", "1"), ("tokens", ("x",))), [env], {})[0]

                def f(acc, el):
                    return RC.concat(acc, RC.rstrip(el, "0"))
                    yield

                ref = drive(RC.fold(f, RC.const("1"), RC.tokens(list(s1))))
                g = good + (mine == tuple(ref))
            else:
                env = {"x": s1, "X": (), "acc": None, "e": None}
                mine = eval_expr(("map", ("concat", ("e",), ("e",)), ("split", ("x",), "+")), [env], {})[0]

                def f(el):
                    return RC.concat(el, el)
                    yield
                ref = drive(RC.map_(f, RC.split(list(s1), "+")))
                g = good + (mine == tuple(tuple(x) for x in ref))
            good = g
        ok[nm] = good / 1000
    res["a_combinators_vs_recomb"] = ok
    res["a_pass"] = all(v == 1.0 for v in ok.values())
    # (b) TF-0 add, mul1 with the L2b-0 hand mulNM program on the L2b-0 R bin 11-20 (500 examples)
    ctx = load_modules(voc, ["add", "mul1"])
    rng = random.Random("L2b-0:R:%s:%s" % ("mulNM", "ood_11-20"))
    exs = [l2b_r.example("mulNM", rng, 11, 20, None) for _ in range(500)]
    backends = {m: (lambda ps, m=m: [list(o) if o is not None else ["?"] for o in ctx[m].decode(ps)])
                for m in ("add", "mul1")}
    t1 = time.process_time()
    outs, calls = RC.execute(RC.PROGRAMS["mulNM"], [p for p, _ in exs], backends)
    acc_recomb = sum(o == ans for o, (_, ans) in zip(outs, exs)) / len(exs)
    H = ("fold", ("call", "add", ("rstrip", ("concat", ("const", "0"), ("acc",)), "0"),
                  ("call", "mul1", ("X", 0), ("e",))), ("const", "0"), ("rev", ("tokens", ("X", 1))))
    kind = {"*": "op", "+": "op"}
    envs = [env_of_prompt(p, kind, 2) for p, _ in exs]
    mine = eval_expr(H, envs, ctx)
    acc_mine = sum(o == tuple(ans) for o, (_, ans) in zip(mine, exs)) / len(exs)
    res["b_mulNM_11-20"] = {"examples": len(exs), "accuracy_recomb_execute": acc_recomb,
                            "accuracy_ext1_evaluator": acc_mine, "expression": show(H), "size": size(H),
                            "cpu_seconds": round(time.process_time() - t1, 1),
                            "module_table_sizes": {m: [ctx[m].data["table_size"], ctx[m].data["expected_table_size"]]
                                                   for m in ("add", "mul1")}}
    res["b_pass"] = acc_recomb == 1.0 and acc_mine == 1.0
    res["pass"] = res["a_pass"] and res["b_pass"]
    (d / "ab.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res), flush=True)



# ================================================================ task data
class TaskData:
    def __init__(self, task, voc):
        import tf0
        import e_tasks as E
        T = voc.T
        self.task, self.voc = task, voc
        self.kind = E.kind_of_token(task)
        self.symbols = sorted({tk for tk, kd in E.SYMBOLS[task]["input"].values() if kd == "digit"})
        train = tf0.training(task, 100000)
        self.train = train
        self.fit = [(p, a) for p, a, n in train if 1 <= n <= 7]
        self.sel = [(p, a) for p, a, n in train if 8 <= n <= 10]
        S = lambda ids: tuple(T.VOCAB[i] for i in ids)                     # noqa: E731
        self.fit_s = [(S(p), S(a[:-1])) for p, a in self.fit]
        self.sel_s = [(S(p), S(a[:-1])) for p, a in self.sel]
        from collections import Counter
        cnt = Counter(len(segments(env_of_prompt(p, self.kind, 1)["x"], self.kind)) for p, _ in self.sel_s)
        self.k = cnt.most_common(1)[0][0]
        self.fmt = module_format([list(p) for p, _ in self.fit_s + self.sel_s], self.kind)


def widths_of(k):
    if k <= 1:
        return ["L1", "L1+1"]
    return ["L%d" % (i + 1) for i in range(k)] + ["max", "max+1", "sum", "sum+1"]


def width_value(name, segs):
    L = [len(s) for s in segs]
    if name.startswith("L"):
        j = name[1:].split("+")
        i = int(j[0]) - 1
        v = L[i] if i < len(L) else 0
        return v + (1 if len(j) > 1 else 0)
    if name.startswith("max"):
        return max(L) + (1 if name.endswith("+1") else 0)
    return sum(L) + (1 if name.endswith("+1") else 0)


def w_structures(td, lib, own_top):
    """[(id, source, routing, cols, reg in ext0 form or None)] ordered small first: |key components|, heads,
    register, then library order, then own rank"""
    T = td.voc.T
    out = []
    for j, (nm, m) in enumerate(lib.items()):
        dd = m.data
        if dd.get("kind", "table") != "table":
            continue
        rt = dd["routing"]
        full = ["x"] + ["r%d_%d" % (h, l) for h in range(len(rt)) for l in (0, 1)] + (["reg"] if dd.get("reg") else [])
        cols = [full.index(c) for c in dd["comps"]]
        reg = None
        if dd.get("reg"):
            al = dd["reg"]["alphabet"]
            reg = {"id": "module:%s" % nm, "alphabet": [[T.TOK[a]] if a in T.TOK else [-99] for a in al],
                   "trans": dd["reg"]["trans"], "cfg": {"routing": []}}
        out.append(("lib:%s" % nm, j, rt, cols, reg))
    for r, t in enumerate(own_top):
        rt = t["routing"]
        out.append(("own:%d" % r, 100 + r, rt, list(range(1 + 2 * len(rt))), None))
    out.sort(key=lambda z: (len(z[3]), len(z[2]), z[4] is not None, z[1]))
    return out


def own_top(task):
    f = HERE / "results" / "EXT-0" / "cache" / task / "base.json"
    return json.loads(f.read_text())["top"] if f.exists() else []


class WData:
    """fit / select data with the padded target z for one (width, c)"""

    def __init__(self, td, wname, c):
        import ext0
        T = td.voc.T
        self.ok = True

        def z_of(p, y):
            segs = env_of_prompt(p, td.kind, td.k)["X"] or (env_of_prompt(p, td.kind, 1)["x"],)
            ell = width_value(wname, segs)
            if len(y) > ell:
                return None
            return tuple(y) + (c,) * (ell - len(y))
        fit = [(p, z_of(p, y)) for p, y in td.fit_s]
        sel = [(p, y, z_of(p, y)) for p, y in td.sel_s]
        self.total = len(sel)
        good = [(p, y, z) for p, y, z in sel if z is not None and rstrip_(z, c) == tuple(y)]
        self.n_valid = len(good)
        if not good or not any(z is not None for _, z in fit):
            self.ok = False
            return
        self.Dfit = ext0.Data([([T.TOK[t] for t in p], [T.TOK[t] for t in z] + [T.EOS]) for p, z in fit
                               if z is not None], td.voc.tok)
        self.Dsel = ext0.Data([([T.TOK[t] for t in p], [T.TOK[t] for t in z] + [T.EOS]) for p, _, z in good],
                              td.voc.tok)


def w_score(W, cfg, cols):
    import ext0
    if not W.ok:
        return 0.0, 0, 1.0
    Rf = ext0.rows(W.Dfit, cfg, {})[:, cols]
    Rs = ext0.rows(W.Dsel, cfg, {})[:, cols]
    u, inv = np.unique(Rf, axis=0, return_inverse=True)
    inv = inv.reshape(-1).astype(np.int64)
    yv, yd = np.unique(W.Dfit.y, return_inverse=True)
    ny = len(yv)
    uu, ii = np.unique(inv * ny + yd, return_inverse=True)
    cc = np.bincount(ii.reshape(-1), weights=W.Dfit.sw)
    k, yy = uu // ny, uu % ny
    order = np.lexsort((yy, -cc, k))
    k, yy = k[order], yy[order]
    first = np.ones(len(k), dtype=bool)
    first[1:] = k[1:] != k[:-1]
    out = np.full(len(u), -1, dtype=np.int64)
    out[k[first]] = yv[yy[first]]
    pred = ext0.lookup(u, out, Rs)
    bad = pred != W.Dsel.y
    ex_ok = np.bincount(W.Dsel.si, weights=bad.astype(float), minlength=W.Dsel.n) == 0
    return float(W.Dsel.w[ex_ok].sum() / W.total), int(len(u)), float((pred < 0).mean())


def run_w(td, lib, own, budget_cpu=None, log=None):
    """W candidates in order; returns (adopted or None, records)"""
    t0 = time.process_time()
    structs = w_structures(td, lib, own)
    recs, adopted = [], None
    cache = {}
    for wname in widths_of(td.k):
        for c in td.symbols:
            cache[(wname, c)] = None
    order = [(s_, wname, c) for s_ in structs for wname in widths_of(td.k) for c in td.symbols]
    for sid, _, rt, cols, reg in [(s_[0], s_[1], s_[2], s_[3], s_[4]) for s_ in structs]:
        pass
    for s_, wname, c in order:
        if budget_cpu is not None and time.process_time() - t0 > budget_cpu:
            break
        if cache[(wname, c)] is None:
            cache[(wname, c)] = WData(td, wname, c)
        W = cache[(wname, c)]
        cfg = {"routing": s_[2]}
        if s_[4]:
            cfg["reg"] = s_[4]
        sc, tsz, miss = w_score(W, cfg, s_[3])
        rec = {"structure": s_[0], "routing": s_[2], "cols": s_[3], "width": wname, "c": c, "select": sc,
               "table": tsz, "missing_key_step_rate": miss}
        recs.append(rec)
        if log:
            log(rec)
        if sc >= ADOPT:
            adopted = dict(rec, reg=s_[4])
            break
    return adopted, recs, round(time.process_time() - t0, 1)


def w_module(td, ad, name):
    """the adopted W candidate as a module (pure data): table refit on the whole training set (lengths 1-10)"""
    import ext0
    T = td.voc.T
    c, wname = ad["c"], ad["width"]
    pairs = []
    for p, y in td.fit_s + td.sel_s:
        segs = env_of_prompt(p, td.kind, td.k)["X"] or (env_of_prompt(p, td.kind, 1)["x"],)
        ell = width_value(wname, segs)
        if len(y) <= ell:
            pairs.append(([T.TOK[t] for t in p], [T.TOK[t] for t in tuple(y) + (c,) * (ell - len(y))] + [T.EOS]))
    D = ext0.Data(pairs, td.voc.tok)
    cfg = {"routing": ad["routing"]}
    if ad.get("reg"):
        cfg["reg"] = ad["reg"]
    cols = ad["cols"]
    R = ext0.rows(D, cfg, {})[:, cols]
    u, inv = np.unique(R, axis=0, return_inverse=True)
    inv = inv.reshape(-1).astype(np.int64)
    yv, yd = np.unique(D.y, return_inverse=True)
    ny = len(yv)
    uu, ii = np.unique(inv * ny + yd, return_inverse=True)
    cc = np.bincount(ii.reshape(-1), weights=D.sw)
    k, yy = uu // ny, uu % ny
    order = np.lexsort((yy, -cc, k))
    k, yy = k[order], yy[order]
    first = np.ones(len(k), dtype=bool)
    first[1:] = k[1:] != k[:-1]
    out = np.full(len(u), -1, dtype=np.int64)
    out[k[first]] = yv[yy[first]]
    rt = ad["routing"]
    full = ["x"] + ["r%d_%d" % (h, l) for h in range(len(rt)) for l in (0, 1)] + (["reg"] if ad.get("reg") else [])
    comps = [full[j] for j in cols]
    regcol = comps.index("reg") if "reg" in comps else None

    def sval(v, j):
        if j == regcol:
            return DEAD_S if v == ext0.DEAD else "q%d" % int(v)
        return EMPTY_S if v == ext0.EMPTY else T.VOCAB[int(v)]
    reg = None
    if ad.get("reg"):
        reg = {"alphabet": [T.VOCAB[r[0]] if r[0] >= 0 else "?" for r in ad["reg"]["alphabet"]],
               "trans": ad["reg"]["trans"]}
    return {"name": name, "task": td.task, "kind": "table", "source": "EXT-1 W: %s width %s c %s" % (
        ad["structure"], wname, c), "format": td.fmt, "routing": rt, "comps": comps, "reg": reg,
        "table": {"keys": [[sval(v, j) for j, v in enumerate(row)] for row in u.tolist()],
                  "out": [T.VOCAB[int(o)] for o in out.tolist()]},
        "rstrip": c, "table_size": int(len(u)), "expected_table_size": None,
        "training": "the whole training set (lengths 1-10), target z (width %s, c %s)" % (wname, c)}


def select_accuracy(td, fn_outputs):
    """example exact match on the select set; fn_outputs: list aligned with td.sel_s"""
    good = sum(o is not None and tuple(o) == tuple(y) for o, (_, y) in zip(fn_outputs, td.sel_s))
    return good / len(td.sel_s)


H1 = ("fold", ("call", "binary_addition", ("concat", ("const", "0"), ("acc",)), ("call", "mul1", ("X", 0), ("e",))),
      ("const", "0"), ("rev", ("tokens", ("X", 1))))
H2 = ("fold", ("call", "binary_addition", ("concat", ("const", "0"), ("acc",)),
               ("call", "mul1", ("rstrip", ("X", 0), "0"), ("e",))),
      ("const", "0"), ("rev", ("tokens", ("X", 1))))


def cmd_check_d(a):
    """14.5-2 (d): binary_addition by W (library = the initial modules) -> add2; H1, H2 on the binary_multiplication
    select set with add2 and TF-0 mul1.  Both < 0.999 -> stop and report (with missing-key calls)."""
    ensure_modules()
    voc = setup()
    d = OUT / "checks"
    d.mkdir(parents=True, exist_ok=True)
    lib = load_modules(voc, list(TF0_MODULES) + list(EXT0_MODULES))
    t0 = time.process_time()
    td = TaskData("binary_addition", voc)
    ad, recs, cpu_w = run_w(td, lib, own_top("binary_addition"))
    res = {"binary_addition_W": {"adopted": {k: v for k, v in (ad or {}).items() if k != "reg"} if ad else None,
                                 "candidates_tried": len(recs), "cpu_seconds": cpu_w,
                                 "best": max(recs, key=lambda r: r["select"]) if recs else None}}
    if ad is None:
        res["pass"] = False
        res["stop"] = "binary_addition not adopted by W: add2 unavailable"
        (d / "d.json").write_text(json.dumps(res, indent=1))
        print(json.dumps(res), flush=True)
        return
    mod = w_module(td, ad, "binary_addition")
    (d / "add2_module.json").write_text(json.dumps(mod))
    lib["binary_addition"] = Module(mod, voc)
    LIB_CTX["binary_addition"] = lib["binary_addition"]
    tm = TaskData("binary_multiplication", voc)
    envs = [env_of_prompt(p, tm.kind, tm.k) for p, _ in tm.sel_s]
    for nm, H in (("H1", H1), ("H2", H2)):
        for m in lib.values():
            m.memo.clear()
        outs = eval_expr(H, envs, lib)
        acc = select_accuracy(tm, outs)
        # missing-key calls: re-run the calls of failed examples and record the first failing module call
        fails = []
        for (p, y), o, env in zip(tm.sel_s, outs, envs):
            if o is None and len(fails) < 20:
                fails.append({"prompt": "".join(p), "answer": "".join(y), "first_failed_call": first_failed_call(
                    H, env, lib)})
        res[nm] = {"expression": show(H), "size": size(H), "body_size": size(H[1]), "select_accuracy": acc,
                   "select_examples": len(tm.sel_s), "failed_examples": int(sum(o is None for o in outs)),
                   "wrong_examples": int(sum(o is not None and tuple(o) != tuple(y) for o, (_, y) in
                                             zip(outs, tm.sel_s))),
                   "failed_call_samples": fails}
    res["pass"] = res["H1"]["select_accuracy"] >= ADOPT or res["H2"]["select_accuracy"] >= ADOPT
    res["cpu_seconds"] = round(time.process_time() - t0, 1)
    (d / "d.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items()
                                                             if kk != "failed_call_samples"}) for k, v in
                      res.items()}), flush=True)


def first_failed_call(H, env, ctx):
    """trace one environment: the first module call (name, prompt) whose output is None"""
    log = []

    class Tr:
        def __init__(self, m):
            self.m = m

        def call_many(self, args):
            r = self.m.call_many(args)
            for a_, o in zip(args, r):
                if o is None and not log:
                    log.append({"module": self.m.name, "prompt": "".join(self.m.prompt(a_))})
            return r
    eval_expr(H, [env], {k: Tr(v) for k, v in ctx.items()})
    return log[0] if log else None



# ================================================================ C: typed bottom-up enumeration with observational equivalence
N_ENV = 32                     # search environments (recorded): 32 select-set inputs, each with a random acc / e
PRE_OK = 31                    # a closed candidate right on >= 31 of the 32 search inputs is checked on the select set
SEQ_CAP = 96                   # a value longer than this many tokens is a failure (recorded)
BANK_CAP = 600_000             # entries kept per enumeration (memory); reaching it ends the enumeration ("cap")


class Enum:
    def __init__(self, td, ctx, rng_seed):
        self.td, self.ctx = td, ctx
        rng = random.Random(rng_seed)
        idx = rng.sample(range(len(td.sel_s)), N_ENV)
        self.sample = [td.sel_s[i] for i in idx]
        syms = td.symbols
        self.envs = []
        for p, _ in self.sample:
            env = env_of_prompt(p, td.kind, td.k)
            env["acc"] = tuple(rng.choice(syms) for _ in range(rng.randint(1, 8)))
            env["e"] = (rng.choice(syms),) if rng.random() < 0.5 else tuple(rng.choice(syms) for _ in range(
                rng.randint(1, 4)))
            self.envs.append(env)
        self.target = [tuple(y) for _, y in self.sample]
        self.ops = sorted({t for t, kd in td.kind.items() if kd == "op" and any(t in p for p, _ in td.sel_s[:200])})
        self.k = td.k if td.k >= 2 else 0
        self.mods = {nm: m for nm, m in ctx.items()}
        self.bank = {}                 # size -> list of (expr, typ, fv, vals)
        self.seen = set()
        self.count = 0
        self.evaluated = 0

    def keep(self, size_, expr, typ, fv, vals):
        self.evaluated += 1
        if all(v is None for v in vals):
            return None
        h = hash((typ, vals))
        if h in self.seen:
            return None
        self.seen.add(h)
        ent = (expr, typ, fv, vals)
        self.bank.setdefault(size_, []).append(ent)
        self.count += 1
        return ent

    def S(self, n, fv_ok=None):
        return [e for e in self.bank.get(n, []) if e[1] == "S" and (fv_ok is None or e[2] <= fv_ok)]

    def L(self, n):
        return [e for e in self.bank.get(n, []) if e[1] == "L"]

    def gen_size(self, n, on_closed):
        """all new entries of size n; on_closed(expr, vals) is called for every new closed S entry"""
        cap = lambda v: None if v is None or len(v) > SEQ_CAP else v            # noqa: E731
        new = []

        def emit(expr, typ, fv, vals):
            ent = self.keep(n, expr, typ, fv, vals)
            if ent is not None:
                new.append(ent)
                if typ == "S" and not fv:
                    on_closed(expr, vals)
            return self.count < BANK_CAP
        if n == 1:
            emit(("x",), "S", frozenset(), tuple(v["x"] for v in self.envs))
            for i in range(self.k):
                emit(("X", i), "S", frozenset(), tuple(v["X"][i] if len(v["X"]) > i else None for v in self.envs))
            for c in self.td.symbols:
                emit(("const", c), "S", frozenset(), tuple((c,) for _ in self.envs))
            emit(("acc",), "S", frozenset(["acc"]), tuple(v["acc"] for v in self.envs))
            emit(("e",), "S", frozenset(["e"]), tuple(v["e"] for v in self.envs))
            return new
        # unary
        for e in self.S(n - 1):
            ex, _, fv, vals = e
            for c in self.td.symbols:
                if not emit(("rstrip", ex, c), "S", fv, tuple(None if v is None else rstrip_(v, c) for v in vals)):
                    return new
            if not emit(("tokens", ex), "L", fv, tuple(None if v is None else tokens_(v) for v in vals)):
                return new
            for op in self.ops:
                if not emit(("split", ex, op), "L", fv, tuple(None if v is None else split_(v, op) for v in vals)):
                    return new
            for nm, m in self.mods.items():
                if m.arity == 1:
                    if not emit(("call", nm, ex), "S", fv, self.call(m, [vals])):
                        return new
        for e in self.L(n - 1):
            ex, _, fv, vals = e
            if not emit(("rev", ex), "L", fv, tuple(None if v is None else rev_list_(v) for v in vals)):
                return new
        # binary
        for a in range(1, n - 1):
            b = n - 1 - a
            Sa, Sb = self.S(a), self.S(b)
            for ea in Sa:
                for eb in Sb:
                    fv = ea[2] | eb[2]
                    if not emit(("concat", ea[0], eb[0]), "S", fv, tuple(
                            None if x is None or y is None else cap(x + y) for x, y in zip(ea[3], eb[3]))):
                        return new
                    for nm, m in self.mods.items():
                        if m.arity == 2:
                            if not emit(("call", nm, ea[0], eb[0]), "S", fv, self.call(m, [ea[3], eb[3]])):
                                return new
        # map(body1, L): body uses e (and no acc)
        for a in range(1, min(BODY_MAX, n - 2) + 1):
            b = n - 1 - a
            bodies = [e for e in self.S(a) if "e" in e[2] and "acc" not in e[2]]
            for eb in bodies:
                for el in self.L(b):
                    expr = ("map", eb[0], el[0])
                    if not emit(expr, "L", el[2], tuple(eval_expr(expr, self.envs, self.ctx))):
                        return new
        # fold(body2, init, L): body uses acc or e
        for a in range(1, min(BODY_MAX, n - 3) + 1):
            bodies = [e for e in self.S(a) if e[2] & {"acc", "e"}]
            if not bodies:
                continue
            for bi in range(1, n - 2 - a + 1):
                c_ = n - 1 - a - bi
                if c_ < 2:
                    continue
                inits, lists = self.S(bi), self.L(c_)
                for eb in bodies:
                    for ei in inits:
                        for el in lists:
                            expr = ("fold", eb[0], ei[0], el[0])
                            vals = tuple(cap(v) for v in eval_expr(expr, self.envs, self.ctx))
                            if not emit(expr, "S", ei[2] | el[2], vals):
                                return new
        return new

    def call(self, m, arg_vals):
        n = len(self.envs)
        idx = [i for i in range(n) if all(a[i] is not None for a in arg_vals)]
        out = [None] * n
        if idx:
            res = m.call_many([tuple(a[i] for a in arg_vals) for i in idx])
            for i, r in zip(idx, res):
                out[i] = r
        return tuple(out)



def typecheck(e, bound=frozenset()):
    """(type, free vars) of an expression in the 11.2 grammar, or raise"""
    op = e[0]
    if op in ("x", "X", "const"):
        return "S", frozenset()
    if op in ("acc", "e"):
        return "S", frozenset([op])
    if op == "rstrip":
        t, fv = typecheck(e[1])
        assert t == "S"
        return "S", fv
    if op in ("tokens", "split"):
        t, fv = typecheck(e[1])
        assert t == "S"
        return "L", fv
    if op == "rev":
        t, fv = typecheck(e[1])
        assert t == "L"
        return "L", fv
    if op == "concat" or op == "call":
        fv = frozenset()
        for a in (e[1:] if op == "concat" else e[2:]):
            t, f = typecheck(a)
            assert t == "S"
            fv |= f
        return "S", fv
    if op == "fold":
        tb, _ = typecheck(e[1])
        ti, fi = typecheck(e[2])
        tl, fl = typecheck(e[3])
        assert tb == "S" and ti == "S" and tl == "L"
        return "S", fi | fl
    if op == "map":
        tb, fb = typecheck(e[1])
        tl, fl = typecheck(e[2])
        assert tb == "S" and tl == "L" and "acc" not in fb
        return "L", fl
    raise ValueError(op)


def cmd_check_c(a):
    """14.3-1 (c) with 14.5-2: does the enumerator generate H1 and H2 (or an observationally equivalent canonical
    representative) within the size bounds?  Grammar membership is checked separately (type, sizes)."""
    voc = setup()
    d = OUT / "checks"
    lib = load_modules(voc, list(TF0_MODULES) + list(EXT0_MODULES))
    mod = json.loads((d / "add2_module.json").read_text())
    lib["binary_addition"] = Module(mod, voc)
    LIB_CTX["binary_addition"] = lib["binary_addition"]
    td = TaskData("binary_multiplication", voc)
    res = {"grammar": {}}
    for nm, H in (("H1", H1), ("H2", H2)):
        t, fv = typecheck(H)
        res["grammar"][nm] = {"expression": show(H), "type": t, "closed": not fv, "size": size(H),
                              "body_size": size(H[1]), "within_bounds": size(H) <= TOTAL_MAX and size(H[1]) <= BODY_MAX}
    arms = {"small_library_add2_mul1": ["binary_addition", "mul1"], "full_library": list(lib),
            "no_modules": []}
    budget = float(a.cpu) if a.cpu else 900.0
    res["enumeration"] = {}
    for arm, names in arms.items():
        ctx = {k: lib[k] for k in names}
        E = Enum(td, ctx, "EXT-1:C:binary_multiplication")
        sigH = {nm: tuple(eval_expr(H, E.envs, lib)) for nm, H in (("H1", H1), ("H2", H2))}
        hits, sizes = {}, []
        t0 = time.process_time()

        def on_closed(expr, vals):
            for nm, sg in sigH.items():
                if vals == sg and nm not in hits:
                    hits[nm] = {"size": size(expr), "expression": show(expr)}
        for n in range(1, TOTAL_MAX + 1):
            if arm != "small_library_add2_mul1" and not names and n > 14:
                break
            c0 = E.count
            E.gen_size(n, on_closed)
            sizes.append({"size": n, "new_entries": E.count - c0, "bank": E.count, "evaluated": E.evaluated,
                          "cpu_seconds": round(time.process_time() - t0, 1), "bank_cap_reached": E.count >= BANK_CAP})
            print(arm, sizes[-1], hits, flush=True)
            if E.count >= BANK_CAP or time.process_time() - t0 > budget or len(hits) == 2:
                break
        growth = [sizes[j]["new_entries"] / max(1, sizes[j - 1]["new_entries"]) for j in range(2, len(sizes))
                  if not sizes[j]["bank_cap_reached"]]
        res["enumeration"][arm] = {"modules": names, "per_size": sizes, "H_signature_found": hits,
                                   "growth_factor_last_complete_sizes": growth[-3:],
                                   "reached_size_complete": max([s_["size"] for s_ in sizes
                                                                 if not s_["bank_cap_reached"]] or [0])}
    sm = res["enumeration"]["small_library_add2_mul1"]
    res["pass"] = len(sm["H_signature_found"]) == 2
    res["settings"] = {"N_ENV": N_ENV, "BANK_CAP": BANK_CAP, "SEQ_CAP": SEQ_CAP, "cpu_budget_per_arm": budget,
                       "body_max": BODY_MAX, "total_max": TOTAL_MAX}
    (d / "c.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({"pass": res["pass"], "grammar": res["grammar"],
                      "reached": {k: v["reached_size_complete"] for k, v in res["enumeration"].items()}}), flush=True)


def main():
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    q = sp.add_parser("build-module")
    q.add_argument("--name", required=True)
    sp.add_parser("check-ab")
    sp.add_parser("check-d")
    q = sp.add_parser("check-c")
    q.add_argument("--cpu")
    a = p.parse_args()
    {"build-module": cmd_build_module, "check-ab": cmd_check_ab, "check-d": cmd_check_d, "check-c": cmd_check_c}[a.cmd](a)


if __name__ == "__main__":
    main()
