"""Abstract planning (metacognition over abstraction level), 2026-12-03, dev.

The system first reasons about its own modules at a coarse level of abstraction (how output LENGTH depends on input
lengths, fitted from probing each module on the task's own inputs), plans module compositions in that abstract space,
and only then refines: abstract-consistent plans are verified on concrete data, smallest first.
Pure data: each module's abstract model is (kind, coefficients, residual interval).
"""
import itertools
import time
import numpy as np

import ext1
from ext1 import eval_expr


def _probe_args(td, envp, a, n, rng):
    segs = []
    for p, _ in td.fit_s[:3000:7] + td.sel_s[:600:3]:
        e = envp(p, td.kind, td.k)
        if len(e["X"]) == td.k:
            segs.extend(e["X"] if td.k > 1 else [e["x"]])
    segs = list(dict.fromkeys(segs))
    # probes of many lengths, drawn from this task's own token statistics (body tokens and segment-final tokens),
    # so a module's length behaviour is seen well beyond the short inputs of the task
    body = [t for s in segs for t in s[:-1]] or [t for s in segs for t in s]
    final = [s[-1] for s in segs if s]
    def one():
        L = int(rng.integers(1, 13))
        return tuple(body[rng.integers(len(body))] for _ in range(L - 1)) + (final[rng.integers(len(final))],)
    return [tuple(one() for _ in range(a)) for _ in range(n)]


def fit_model(m, td, envp, rng, n=48):
    """abstract (length) model of one module, read from calling it on this task's input segments"""
    args = _probe_args(td, envp, m.arity, n, rng)
    try:
        outs = m.call_many(args)
    except Exception:
        return None
    rows = [(np.array([len(s) for s in a], float), len(o)) for a, o in zip(args, outs) if o is not None]
    if len(rows) < max(12, n // 3):
        return None
    L = np.stack([r[0] for r in rows]); y = np.array([r[1] for r in rows], float)
    best = None
    # sum-type: y = c . L + c0   (concat, multiplication)
    A = np.hstack([L, np.ones((len(L), 1))])
    c, *_ = np.linalg.lstsq(A, y, rcond=None)
    c = np.round(c * 4) / 4                                   # coefficients on a quarter grid (pure data, readable)
    r = y - A @ c
    best = ("sum", c[:-1], c[-1], r.min(), r.max())
    # max-type: y = c * max(L) + c0   (addition)
    M = L.max(1)
    B = np.stack([M, np.ones(len(M))], 1)
    d, *_ = np.linalg.lstsq(B, y, rcond=None)
    d = np.round(d * 4) / 4
    r2 = y - B @ d
    if (r2.max() - r2.min()) < (best[4] - best[3]):
        best = ("max", np.array([d[0]]), d[1], r2.min(), r2.max())
    if best[4] - best[3] > 4.01 or (best[1] < 0).any():       # not length-predictable: no abstract model
        return None
    return best


def abs_apply(model, args):
    kind, c, c0, rlo, rhi = model
    los = [a[0] for a in args]; his = [a[1] for a in args]
    if kind == "sum":
        lo = sum(ci * l for ci, l in zip(c, los)) + c0 + rlo
        hi = sum(ci * h for ci, h in zip(c, his)) + c0 + rhi
    else:
        lo = c[0] * np.max(los, 0) + c0 + rlo
        hi = c[0] * np.max(his, 0) + c0 + rhi
    return (np.maximum(lo, 0), hi)


def plan(td, act, envp, log, max_size=7, per_size=400, budget=60.0, rng_seed=0, verify_cap=4000, per_key=6, agree=0.75, cache=None, sel_n=None):
    """enumerate call trees (+ concat) in the abstract length space; verify consistent plans concretely, smallest first.
    returns (expr, select accuracy, stats)"""
    t0 = time.process_time()
    rng = np.random.default_rng(rng_seed)
    models = {}
    for name, m in act.items():
        ck = (name, tuple(td.symbols), td.k)
        if cache is not None and ck in cache:
            md = cache[ck]
        else:
            md = fit_model(m, td, envp, rng)
            if cache is not None:
                cache[ck] = md
        if md is not None:
            models[name] = (m.arity, md)
    # abstract examples: input lengths and target lengths from fit + select data
    exs = []
    for p, y in td.fit_s[:4000:97] + td.sel_s[:2000:83]:
        e = envp(p, td.kind, td.k)
        if len(e["X"]) == td.k:
            exs.append((e, tuple(y)))
    exs = exs[:24]
    tgt = np.array([len(y) for _, y in exs], float)
    tol = 0.01
    k = max(1, td.k)
    leaves = [("x",)] if td.k <= 1 else [("X", i) for i in range(k)]
    by_size = {1: []}
    seen = {}
    for lf in leaves:
        if td.k <= 1:
            v = np.array([len(e["x"]) for e, _ in exs], float)
        else:
            v = np.array([len(e["X"][lf[1]]) for e, _ in exs], float)
        by_size[1].append((lf, (v, v)))
        seen[(tuple(np.round(v, 2)), tuple(np.round(v, 2)))] = seen.get((tuple(np.round(v, 2)), tuple(np.round(v, 2))), 0) + 1
    # relevance abstraction (from data): an input whose length moves the target's length must appear in the plan
    rel = set()
    if td.k > 1:
        many = []
        for p, y in td.fit_s[:6000:13]:
            e = envp(p, td.kind, td.k)
            if len(e["X"]) == td.k:
                many.append(([len(s) for s in e["X"]], len(y)))
        Lm = np.array([m[0] for m in many], float); ym = np.array([m[1] for m in many], float)
        for i in range(td.k):
            if Lm[:, i].std() > 0 and np.corrcoef(Lm[:, i], ym)[0, 1] > 0.1:
                rel.add(("X", i))
    def leaves_of(x):
        if x[0] in ("x", "X"):
            return {x}
        out = set()
        for a in x[1:]:
            if isinstance(a, tuple):
                out |= leaves_of(a)
        return out
    ops = sorted(models.items())
    small = [e for e, _ in exs[:6]]
    stats = {"models": len(models), "consistent": 0, "verified": 0, "relevant": len(rel)}
    done = set()

    def refine(expr):
        """concrete check of an abstract-consistent plan: 6 examples, then all abstract examples, then selection"""
        if expr in done:
            return None
        done.add(expr)
        stats["verified"] += 1
        try:
            outs = eval_expr(expr, small, ext1.LIB_CTX)
            if not all(o is not None and tuple(o) == y for o, (_, y) in zip(outs, exs[:6])):
                return None
            outs = eval_expr(expr, [e for e, _ in exs], ext1.LIB_CTX)
            if not all(o is not None and tuple(o) == y for o, (_, y) in zip(outs, exs)):
                return None
            sel = td.sel_s if sel_n is None else td.sel_s[:sel_n]
            envs = [envp(p, td.kind, td.k) for p, _ in sel]
            outs = eval_expr(expr, envs, ext1.LIB_CTX)
        except Exception:
            return None
        acc = sum(o is not None and tuple(o) == tuple(y) for o, (_, y) in zip(outs, sel)) / len(sel)
        return acc if acc >= 0.999 else None

    def consistent(val):
        lo, hi = val
        return np.mean((lo - tol <= tgt) & (tgt <= hi + tol)) >= agree   # abstraction may miss degenerate cases (zero)

    def finish(expr, acc):
        stats["cpu"] = round(time.process_time() - t0, 2)
        return expr, acc, stats

    for lf, val in by_size[1]:
        if consistent(val) and rel <= {lf}:
            stats["consistent"] += 1
            acc = refine(lf)
            if acc:
                return finish(lf, acc)

    def gen(s):
        for s1 in range(1, s - 1):                      # concat (length adds exactly)
            for (e1, v1) in by_size.get(s1, []):
                for (e2, v2) in by_size.get(s - 1 - s1, []):
                    yield ("concat", e1, e2), (v1[0] + v2[0], v1[1] + v2[1])
        for name, (a, md) in ops:
            if s - 1 < a:
                continue
            for parts in _compositions(s - 1, a):
                pools = [by_size.get(q, []) for q in parts]
                if any(not p for p in pools):
                    continue
                n_comb = 1
                for p in pools:
                    n_comb *= len(p)
                if n_comb > 200_000:
                    continue
                for combo in itertools.product(*pools):
                    yield ("call", name) + tuple(e for e, _ in combo), abs_apply(md, [v for _, v in combo])

    for s in range(2, max_size + 1):
        cur = []
        for n_c, (expr, val) in enumerate(gen(s)):
            if n_c % 2000 == 0 and time.process_time() - t0 > budget:
                return finish(None, 0.0)
            lo, hi = val
            if consistent(val) and rel <= leaves_of(expr):
                stats["consistent"] += 1
                if stats["verified"] < verify_cap:
                    acc = refine(expr)
                    if acc:
                        return finish(expr, acc)
            key = (tuple(np.round(lo, 2)), tuple(np.round(hi, 2)))
            if seen.get(key, 0) >= per_key:              # abstraction is lossy: keep several concrete readings per value
                continue
            seen[key] = seen.get(key, 0) + 1
            if np.mean(lo - tol > tgt) > 1 - agree:      # every abstract op is monotone non-decreasing: prune
                continue
            cur.append((float(np.abs((lo + hi) / 2 - tgt).mean()), len(cur), expr, val))
        # keep the values closest to the target (abstract heuristic: distance in length space)
        cur.sort(key=lambda r: (r[0], r[1]))
        by_size[s] = [(r[2], r[3]) for r in cur[:per_size]]
    return finish(None, 0.0)


def _compositions(total, parts):
    if parts == 1:
        yield (total,)
        return
    for first in range(1, total - parts + 2):
        for rest in _compositions(total - first, parts - 1):
            yield (first,) + rest
