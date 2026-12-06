"""Prototype (design chat, exploratory): data-driven fold decomposition.

Generic, task-agnostic rule: if y = fold(f, init, L(input)) where L takes the tokens of one input segment
(in order or reversed), then for the sub-input whose segment is that list's prefix (segment prefix or suffix), the
program's output is the fold state.  Sub-inputs that occur in the training data give concrete body examples
(acc_i, e_i) -> acc_{i+1}.  The body is then found by bottom-up enumeration on those concrete examples, keeping only
values defined on every example (a correct body's subexpressions are defined wherever the body is), deduplicated by
value vector.  Then init is chosen from small candidates and the whole fold is checked on the select set.
"""
import sys
import time
import wclock
import itertools
from collections import defaultdict

sys.path.insert(0, ".")
from ext1 import (setup, load_modules, Module, LIB_CTX, OUT, TaskData, env_of_prompt, eval_expr, show, size,  # noqa
                  select_accuracy, TF0_MODULES, EXT0_MODULES)
import json


CEGIS = True
STATS = []


def list_sources(k):
    """(name, segment index, mode): mode 'pre' = tokens(X_j) (prefix i <-> X_j[:i]),
    'suf' = rev_list(tokens(X_j)) (prefix i <-> X_j[-i:])"""
    out = []
    for j in range(k):
        out.append(("tokens(X%d)" % (j + 1), j, "pre"))
        out.append(("rev_list(tokens(X%d))" % (j + 1), j, "suf"))
    return out


def list_expr(j, mode):
    t = ("tokens", ("X", j))
    return t if mode == "pre" else ("rev", t)


def body_examples(td, j, mode, max_ex=400):
    """concrete (env with acc, e) -> target, from fit examples whose sub-inputs occur in the training data"""
    wclock.tick("body_examples")
    table = {}
    for p, y in td.fit_s + td.sel_s:
        env = env_of_prompt(p, td.kind, td.k)
        if env["X"]:
            table[env["X"]] = tuple(y)
    exs = []
    seen = set()
    for p, y in td.fit_s:
        env = env_of_prompt(p, td.kind, td.k)
        X = env["X"]
        if not X:
            continue
        seg = X[j]
        L = list(seg) if mode == "pre" else list(reversed(seg))
        for i in range(1, len(L)):
            def sub(n):
                s = seg[:n] if mode == "pre" else seg[len(seg) - n:]
                return X[:j] + (tuple(s),) + X[j + 1:]
            a, b = table.get(sub(i)), table.get(sub(i + 1))
            if a is None or b is None:
                continue
            key = (X, i)
            if key in seen:
                continue
            seen.add(key)
            e = dict(env, acc=a, e=(L[i],))
            exs.append((e, b))
            if len(exs) >= max_ex:
                return exs
    return exs


DEADLINE = None            # process-time deadline set by a metacognitive scheduler (None = no limit)


def _late():
    return DEADLINE is not None and time.process_time() > DEADLINE


def enumerate_body(exs, lib, symbols, k, max_size=8, cap=2_000_000, log=print):
    """bottom-up enumeration of string-valued bodies over concrete envs; returns the first expression whose values
    equal the targets on every example"""
    envs = [e for e, _ in exs]
    target = tuple(t for _, t in exs)
    bank = defaultdict(list)          # size -> [(expr, values)]
    seen = {}
    t0 = time.process_time()

    def add(expr, vals, s):
        if any(v is None for v in vals):
            return None
        if any(len(v) > 96 for v in vals):
            return None
        key = tuple(vals)
        if key in seen:
            return None
        seen[key] = expr
        bank[s].append((expr, key))
        if key == target:
            return expr
        return None

    leaves = [("acc",), ("e",), ("x",)] + [("X", j) for j in range(k)] + [("const", c) for c in symbols]
    for lf in leaves:
        r = add(lf, eval_expr(lf, envs, lib), 1)
        if r:
            return r, seen
    mods = [(nm, m.fmt["arity"]) for nm, m in lib.items()]
    for s in range(2, max_size + 1):
        n_before = len(seen)
        # unary rstrip(a, c)
        for a, va in list(bank[s - 1]):
            for c in symbols:
                r = add(("rstrip", a, c), [None if v is None else tuple(_rstrip(v, c)) for v in va], s)
                if r:
                    return r, seen
        # binary concat and arity-2 calls: sizes s1 + s2 = s - 1
        for s1 in range(1, s - 1):
            s2 = s - 1 - s1
            for (a, va), (b, vb) in itertools.product(bank[s1], bank[s2]):
                if _late():
                    return None, seen
                r = add(("concat", a, b), [x + y for x, y in zip(va, vb)], s)
                if r:
                    return r, seen
                for nm, ar in mods:
                    if ar != 2:
                        continue
                    m = lib[nm]
                    vals = m.call_many(list(zip(va, vb)))
                    r = add(("call", nm, a, b), vals, s)
                    if r:
                        return r, seen
            if len(seen) > cap:
                log("cap at size", s)
                return None, seen
        # arity-1 calls
        if _late():
            return None, seen
        for a, va in list(bank[s - 1]):
            for nm, ar in mods:
                if ar == 1:
                    vals = lib[nm].call_many([(v,) for v in va])
                    r = add(("call", nm, a), vals, s)
                    if r:
                        return r, seen
        log("  size %d: +%d values (total %d, %.0fs cpu)" % (s, len(seen) - n_before, len(seen),
                                                               time.process_time() - t0))
    return None, seen


def enumerate_body_cegis(exs, lib, symbols, k, max_size=8, n0=3, log=print, stats=None):
    """CEGIS over the smallest examples: equivalence classes are judged on a few small examples (bounded behaviour
    space); a candidate matching them is checked on all examples; a failing example is added and the enumeration
    restarts.  Cost scales with distinct behaviours on the active examples, not with the number of expressions."""
    order = sorted(range(len(exs)), key=lambda i: sum(len(v) for v in (exs[i][0]["acc"] or (), exs[i][1])) +
                   sum(len(v) for v in exs[i][0]["X"]))
    active = order[:n0]
    rounds, total_vals, peak = 0, 0, 0
    while True:
        if _late():
            return None
        rounds += 1
        sub = [exs[i] for i in active]
        body, seen = enumerate_body(sub, lib, symbols, k, max_size=max_size, log=lambda *a: None)
        total_vals += len(seen)
        peak = max(peak, len(seen))
        if body is None:
            if stats is not None:
                stats.update(rounds=rounds, values=total_vals, peak=peak, active=len(active))
            return None
        vals = eval_expr(body, [e for e, _ in exs], lib)
        bad = [i for i, (v, (_, t)) in enumerate(zip(vals, exs)) if v is None or tuple(v) != tuple(t)]
        if not bad:
            if stats is not None:
                stats.update(rounds=rounds, values=total_vals, peak=peak, active=len(active))
            return body
        nxt = min(bad, key=lambda i: order.index(i))
        active.append(nxt)


def _rstrip(seq, tok):
    s = list(seq)
    while len(s) > 1 and s[-1] == tok:
        s.pop()
    return s


def solve(task, lib, voc, max_size=7, n_ex=200, log=print):
    td = TaskData(task, voc)
    k = td.k
    res = []
    for ms in range(5, max_size + 1):          # iterative deepening across list hypotheses
      for name, j, mode in list_sources(k):
        exs = body_examples(td, j, mode, max_ex=n_ex)
        log("%s: [size<=%d] fold over %s, %d body examples" % (task, ms, name, len(exs)))
        if len(exs) < 20:
            continue
        if CEGIS:
            st = {}
            body = enumerate_body_cegis(exs, lib, td.symbols, k, max_size=ms, log=log, stats=st)
            log("  cegis: %s" % st)
            STATS.append((name, ms, st))
        else:
            body, _ = enumerate_body(exs, lib, td.symbols, k, max_size=ms, log=log)
        if body is None:
            continue
        log("  body found: %s (size %d)" % (show(body), size(body)))
        envs = [env_of_prompt(p, td.kind, td.k) for p, _ in td.sel_s]
        inits = [("const", c) for c in td.symbols] + [("X", i) for i in range(k)]
        for init in inits:
            expr = ("fold", body, init, list_expr(j, mode))
            acc = select_accuracy(td, eval_expr(expr, envs, lib))
            log("  %s -> select %.4f" % (show(expr), acc))
            res.append((acc, expr))
            if acc >= 0.999:
                return expr, acc, res
    return None, 0.0, res


if __name__ == "__main__":
    task = sys.argv[1] if len(sys.argv) > 1 else "binary_multiplication"
    names = sys.argv[2].split(",") if len(sys.argv) > 2 else list(TF0_MODULES) + list(EXT0_MODULES)
    voc = setup()
    lib = load_modules(voc, [n for n in names if n not in ("binary_addition", "none")])
    if names == ["none"]:
        lib = {}
        LIB_CTX.clear()
    if "binary_addition" in names or len(sys.argv) <= 2:
        mod = json.loads((OUT / "checks" / "add2_module.json").read_text())
        lib["binary_addition"] = Module(mod, voc)
        LIB_CTX["binary_addition"] = lib["binary_addition"]
    t0 = time.process_time()
    expr, acc, _ = solve(task, lib, voc)
    print("RESULT", task, show(expr) if expr else None, acc, "cpu %.0fs" % (time.process_time() - t0), flush=True)
