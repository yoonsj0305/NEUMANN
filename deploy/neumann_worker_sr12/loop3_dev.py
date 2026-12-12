import json, sys
import loop2
from loop2 import wrap, verify, safe, size

def bidir_stage_R(tasks, unsolved, vocab_u, inv, invs, pool_budget, costs):
    U = list(unsolved)
    if not U:
        return ([], {}, 0)
    UN, BI = (loop2.UNARY, loop2.BINARY)
    reqs, term_u, term_b = ({}, {}, {})
    for i in U:
        chains = loop2.backward_chains(tasks[i], vocab_u, inv, invs)
        idx = {}
        for chain, sets in chains:
            for v0 in sets[0]:
                idx.setdefault(v0, []).append((chain, sets))
        reqs[i] = idx
        tu, tb = ({}, {})
        for chain, sets in chains:
            for f in vocab_u:
                d = tu.setdefault(f, {})
                for v0 in sets[0]:
                    d.setdefault(v0, []).append((chain, sets))
            for op in BI:
                for side in (0, 1):
                    d = tb.setdefault((op, side), {})
                    for v0 in sets[0]:
                        d.setdefault(v0, []).append((chain, sets))
        term_u[i], term_b[i] = (tu, tb)
    xs, spans = ([], {})
    for i in U:
        a = len(xs)
        xs += [x for x, _ in tasks[i]['train']]
        spans[i] = (a, len(xs))
    bank = {0: [('x', tuple(xs))]}
    seen = {tuple(xs)}
    nodes = 0
    found = {}
    allm = {i: [] for i in U}
    big = loop2.DOM['big']

    def ev_u(f, v):
        try:
            w = UN[f](v) if not isinstance(f, tuple) else safe((f[0], f[1], 'x'), v, inv)
        except Exception:
            return None
        return None if w is None or big(w) else w

    def ev_b(op, side, xv, v):
        try:
            w = BI[op](xv, v) if side == 0 else BI[op](v, xv)
        except Exception:
            return None
        return None if w is None or big(w) else w

    def accept(i, full, prog, chain):
        if verify(full, tasks[i], inv):
            if len(allm[i]) < loop2.MATCH_CAP:
                allm[i].append((prog, chain))
            if i not in found:
                found[i] = (full, prog)

    def check(prog, vals):
        for i in U:
            if i in found and len(allm[i]) >= loop2.MATCH_CAP:
                continue
            a, b = spans[i]
            n = b - a
            for chain, sets in reqs[i].get(vals[a], ()):
                if all((vals[a + j] in sets[j] for j in range(n))):
                    accept(i, wrap(chain, prog), prog, chain)
            for f, d in term_u[i].items():
                w0 = ev_u(f, vals[a])
                if w0 is None or w0 not in d:
                    continue
                ws = [ev_u(f, vals[a + j]) for j in range(n)]
                for chain, sets in d[w0]:
                    if all((ws[j] in sets[j] for j in range(n))):
                        accept(i, wrap(chain + (f,), prog), prog, chain + (f,))
            for (op, side), d in term_b[i].items():
                w0 = ev_b(op, side, xs[a], vals[a])
                if w0 is None or w0 not in d:
                    continue
                ws = [ev_b(op, side, xs[a + j], vals[a + j]) for j in range(n)]
                inner = (op, 'x', prog) if side == 0 else (op, prog, 'x')
                for chain, sets in d[w0]:
                    if all((ws[j] in sets[j] for j in range(n))):
                        accept(i, wrap(chain, inner), inner, chain)

    def emit(prog, vals, c):
        nonlocal nodes
        nodes += 1
        check(prog, vals)
        if vals in seen:
            return
        seen.add(vals)
        bank.setdefault(c, []).append((prog, vals))

    def ap1(op, v):
        out = []
        for a in v:
            b = ev_u(op, a)
            if b is None:
                return None
            out.append(b)
        return tuple(out)
    check('x', tuple(xs))
    un = [(op, costs[op]) for op in vocab_u]
    bi = [(op, costs[op]) for op in BI]
    for C in range(1, 40):
        if nodes >= pool_budget:
            break
        for op, c in un:
            if c > C:
                continue
            for prog, v in list(bank.get(C - c, ())):
                nv = ap1(op, v)
                if nv is not None:
                    emit((op[0], op[1], prog) if isinstance(op, tuple) else (op, prog), nv, C)
                if nodes >= pool_budget:
                    break
        for op, c in bi:
            for c1 in range(0, C - c + 1):
                for p1, v1 in list(bank.get(c1, ())):
                    for p2, v2 in list(bank.get(C - c - c1, ())):
                        try:
                            nv = tuple((BI[op](a, b) for a, b in zip(v1, v2)))
                        except Exception:
                            continue
                        if any((big(t) for t in nv)):
                            continue
                        emit((op, p1, p2), nv, C)
                        if nodes >= pool_budget:
                            break
    return ([(i, full, c) for i, (full, c) in found.items()], allm, nodes)
ALPHA = None
ABS_DOMAIN = []
ABS_DEPTH = 3

def congruent_ops(vocab_u, inv, rng, samples=400):
    out = {}
    for f in vocab_u:
        ok = True
        for _ in range(samples):
            a = rng.choice(ABS_DOMAIN)
            u1 = tuple(rng.sample(a, len(a)))
            u2 = tuple(rng.sample(a, len(a)))
            w1 = safe((f[0], f[1], 'x') if isinstance(f, tuple) else (f, 'x'), u1, inv)
            w2 = safe((f[0], f[1], 'x') if isinstance(f, tuple) else (f, 'x'), u2, inv)
            if (w1 is None) != (w2 is None) or (w1 is not None and ALPHA(w1) != ALPHA(w2)):
                ok = False
                break
        if not ok:
            continue
        tab = {}
        for a in ABS_DOMAIN:
            w = safe((f[0], f[1], 'x') if isinstance(f, tuple) else (f, 'x'), a, inv)
            if w is not None:
                tab.setdefault(ALPHA(w), []).append(a)
        out[f] = tab
    return out

def abstract_chains(task, cong):
    ys = [y for _, y in task['train']]
    start = ((), tuple((frozenset([ALPHA(y)]) for y in ys)))
    out, frontier = ([], [start])
    for _ in range(ABS_DEPTH):
        nxt = []
        for chain, sets in frontier:
            for f, tab in cong.items():
                new = []
                for S in sets:
                    acc = set()
                    for a in S:
                        acc.update(tab.get(a, ()))
                    if not acc or len(acc) > 256:
                        new = None
                        break
                    new.append(frozenset(acc))
                if new:
                    nxt.append((chain + (f,), tuple(new)))
        frontier = nxt
        out += frontier
    return out

def bidir_stage_AO(tasks, unsolved, vocab_u, inv, invs, pool_budget, costs):
    import random as _r
    matches, allm, nodes = bidir_stage_R(tasks, unsolved, vocab_u, inv, invs, pool_budget, costs)
    rest = [i for i in unsolved if i not in {m[0] for m in matches}]
    if not rest:
        return (matches, allm, nodes)
    cong = congruent_ops(vocab_u, inv, _r.Random(0))
    BI = loop2.BINARY
    idx = {}
    for i in rest:
        for chain, sets in abstract_chains(tasks[i], cong):
            for a0 in sets[0]:
                idx.setdefault((i, a0), []).append((chain, sets))
    xs, spans = ([], {})
    for i in rest:
        a = len(xs)
        xs += [x for x, _ in tasks[i]['train']]
        spans[i] = (a, len(xs))
    bank = {0: [('x', tuple(xs))]}
    seen = {tuple(xs)}
    n2 = 0
    found = {}
    big = loop2.DOM['big']

    def check(prog, vals):
        for i in rest:
            if i in found:
                continue
            a, b = spans[i]
            for chain, sets in idx.get((i, ALPHA(vals[a])), ()):
                if all((ALPHA(vals[a + j]) in sets[j] for j in range(b - a))):
                    full = wrap(chain, prog)
                    if verify(full, tasks[i], inv):
                        found[i] = (full, prog)
                        break

    def emit(prog, vals, c):
        nonlocal n2
        n2 += 1
        if vals in seen:
            return
        seen.add(vals)
        bank.setdefault(c, []).append((prog, vals))
        check(prog, vals)
    check('x', tuple(xs))
    un = [(op, costs[op]) for op in vocab_u]
    for C in range(1, 40):
        if n2 >= pool_budget:
            break
        for op, c in un:
            if c > C:
                continue
            for prog, v in list(bank.get(C - c, ())):
                p = (op[0], op[1], prog) if isinstance(op, tuple) else (op, prog)
                nv = tuple((safe((op[0], op[1], 'x') if isinstance(op, tuple) else (op, 'x'), t, inv) for t in v))
                if any((t is None or big(t) for t in nv)):
                    continue
                emit(p, nv, C)
                if n2 >= pool_budget:
                    break
        for op, c in [(o, costs[o]) for o in BI]:
            for c1 in range(0, C - c + 1):
                for p1, v1 in list(bank.get(c1, ())):
                    for p2, v2 in list(bank.get(C - c - c1, ())):
                        try:
                            nv = tuple((BI[op](s, t) for s, t in zip(v1, v2)))
                        except Exception:
                            continue
                        if any((big(t) for t in nv)):
                            continue
                        emit((op, p1, p2), nv, C)
                        if n2 >= pool_budget:
                            break
    return (matches + [(i, full, c) for i, (full, c) in found.items()], allm, nodes + n2)

def _multisets(maxlen=12):
    out = [()]

    def rec(prefix, start, left):
        for s in range(start, 4):
            t = prefix + (s,)
            out.append(t)
            if left > 1:
                rec(t, s, left - 1)
    rec((), 0, maxlen)
    return out
