"""Quantity supply: the one interface through which a search receives quantities (C-4). It only re-places what AR58
already computed, in the same order; it adds no operation, policy, inverse search or knowledge selection.
  observed(tab)                 the input index x and the observed references r1..r3 (observed self-reference) on the
                                indices that have three predecessors, with the target vector
  knowledge(lib, cids, idx, ctx) each offered concept as a separate quantity vector (one concept per leaf set, never
                                all at once), kept only if defined on every index; WHICH concepts are offered is the
                                caller's AR58 activation rule
  residuals(tab, lib, zcids, ctx) unique-inverse residual tables y - y(n-1) and y - K(n) (addition has one inverse),
                                kept if >= 8 values, non-negative and of smaller description length; ordered by it
Costs of each kind (applications, CPU) are recorded in ctx.stats["supply"]."""
import time


def _acc(ctx, kind, a0, c0):
    st = ctx.stats.setdefault("supply", {}).setdefault(kind, [0, 0, 0.0])
    st[0] += 1; st[1] += ctx.apps[0] - a0; st[2] += time.process_time() - c0


def observed(tab):
    ns = sorted(tab)
    xs = [n for n in ns if n - 3 in tab]
    ys = tuple(tab[n] for n in xs)
    base = {"x": tuple(xs), "r1": tuple(tab[n - 1] for n in xs), "r2": tuple(tab[n - 2] for n in xs), "r3": tuple(tab[n - 3] for n in xs)}
    return xs, ys, base


def knowledge(lib, cids, idx, ctx):
    a0, c0 = ctx.apps[0], time.process_time()
    out = []
    for cid in cids:
        v = tuple(lib[cid](n) for n in idx)
        if all(x is not None for x in v):
            out.append((cid, v))
    _acc(ctx, "knowledge", a0, c0)
    return out


def residuals(tab, lib, zcids, ctx):
    a0, c0 = ctx.apps[0], time.process_time()
    ns = sorted(tab)
    cands = [("r1", None, {n: tab[n] - tab[n - 1] for n in ns if n - 1 in tab})]
    for cid in zcids:
        kv = {n: lib[cid](n) for n in ns}
        if all(v is not None for v in kv.values()):
            cands.append(("z", cid, {n: tab[n] - kv[n] for n in ns}))
    dl = ctx.sem.dl
    cands = [(q, c, r) for q, c, r in cands if len(r) >= 8 and min(r.values()) >= 0 and dl(r.values()) < dl([tab[n] for n in r])]
    cands.sort(key=lambda c: dl(c[2].values()))
    _acc(ctx, "residual", a0, c0)
    return cands
