"""AR58 structure solving on the substrate (port of l3p1.direct / solve with explicit context; same order of
calls and the same budget splits). Structures:
  ("T", term, cid)                 y(n) = term(x, r1, r2, r3 [, z = K_cid(n)])
  ("R", q, cid, (table, sub))      y(n) = q(n) + S(n), q = y(n-1) or K_cid(n); S solves the residual table
Quantities offered to a search (one concept at a time, as in AR58) come only from nsub.supply."""
from .search import enum_first
from . import supply


def ops(t):
    return 0 if isinstance(t, str) else 1 + sum(ops(c) for c in t[1:])


def ssize(st):
    if st[0] == "T":
        return ops(st[1]) + (0 if st[2] is None else 1)
    return 1 + (0 if st[2] is None else 1) + ssize(st[3][1])


def direct(tab, lib, cids, ctx, t_end, depth):
    xs, ys, base = supply.observed(tab)
    if len(xs) < 5:
        return None
    zs = dict(supply.knowledge(lib, cids, xs, ctx))
    found = []
    for cid, zv in zs.items():
        if ctx.now() > t_end:
            break
        t = enum_first(dict(base, z=zv), ys, ctx, min(t_end, ctx.now() + 0.2), max_ops=2, need=["z"], tag="tiny", depth=depth)
        if t is not None:
            found.append(("T", t, cid))
    if found and min(ssize(f) for f in found) <= 1:
        return min(found, key=ssize)
    t = enum_first(base, ys, ctx, min(t_end, ctx.now() + max(0.2, (t_end - ctx.now()) / (1 + (1 if zs else 0)))), tag="main", depth=depth)
    if t is not None:
        found.append(("T", t, None))
    if not found:
        for cid, zv in zs.items():
            if ctx.now() > t_end:
                break
            left = t_end - ctx.now()
            t = enum_first(dict(base, z=zv), ys, ctx, ctx.now() + max(0.05, left / max(1, len(zs))), need=["z"], tag="concept", depth=depth)
            if t is not None:
                found.append(("T", t, cid)); break
    return min(found, key=ssize) if found else None


def solve(tab, lib, cids, depth, arm, t_end, formed, ctx):
    dmax = ctx.cfg.dmax
    s = direct(tab, lib, cids if arm != "FIX" else [], ctx, ctx.now() + (t_end - ctx.now()) / 2
               if arm in ("NOLAYER", "ML") and depth < (1 if arm == "NOLAYER" else dmax) else t_end, depth)
    if arm in ("FIX", "STD") or depth >= (1 if arm == "NOLAYER" else dmax) or (s is not None and ssize(s) <= 1):
        return s
    cands = supply.residuals(tab, lib, cids if arm == "ML" or (arm == "NOLAYER" and depth == 0) else [], ctx)
    best = s
    for q, cid, r in cands:
        if ctx.now() > t_end:
            break
        sub_cids = cids if arm == "ML" else []
        sub_formed = []
        sub = solve(r, lib, sub_cids, depth + 1, arm, t_end, sub_formed, ctx)
        if sub is not None:
            cand = ("R", q, cid, (r, sub))
            if best is None or ssize(cand) < ssize(best):
                best = cand; chosen = sub_formed + [(r, sub)]
    if best is not None and best[0] == "R":
        formed.extend(chosen)
    return best


def uses(st):
    if st[0] == "T":
        return {st[2]} - {None}
    _, q, cid, (r, sub) = st
    return ({cid} - {None}) | uses(sub)


def residual_layers(st):
    return 0 if st[0] == "T" else 1 + residual_layers(st[3][1])


def show(st):
    if st[0] == "T":
        return f"T[{repr(st[1])}{'' if st[2] is None else ', z=' + str(st[2])}]"
    _, q, cid, (r, sub) = st
    return f"R[{q if cid is None else 'z=' + str(cid)} + {show(sub)}]"
