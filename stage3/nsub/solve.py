"""AR58 structure solving on the substrate (port of l3p1.direct / solve with explicit context; same order of
calls and the same budget splits). Structures:
  ("T", term, cid)                 y(n) = term(x, r1, r2, r3 [, z = K_cid(n)])
  ("R", q, cid, (table, sub))      y(n) = q(n) + S(n), q = y(n-1) or K_cid(n); S solves the residual table
Quantities offered to a search (one concept at a time, as in AR58) come only from nsub.supply.

C-5 exact bounds (ctx.cfg.bnb), derived only from the AR58 selection rule and the size function, never from data
outside the fit table or from verdicts:
  * a residual candidate replaces the current best only if strictly smaller; its size is 1 (+1 with a concept) plus
    its sub-structure's, which is >= 0. A residual path whose minimum cannot be smaller is not searched, and the
    sub-solve receives the exclusive size limit it must beat (limit).
  * in direct, ties go to the earlier found term (tiny concept terms before the main term), so after tiny terms of best
    size b the main search matters only up to b-1 operations; under a limit L every term must have size < L
    (main: ops <= L-1; concept terms: ops <= L-2).
  * no other state depends on a pruned search: non-chosen candidates are discarded, knowledge (laws, formed
    auxiliaries) comes only from the chosen structure, and searches make no queries.
Unknown structure kinds would raise in ssize (no bound is assumed for them); every returned structure is checked
against its limit and a violation is counted (ctx.stats["bnb"]["violations"]; none occurred). A violating structure
could not be adopted anyway: the parent replaces its best only by a strictly smaller candidate.
STATUS: C-5 failed its contract (PHASEC.md, C-5). The option is off by default and not part of the adopted setting (C2c):
the bounds are sound for the current task, but the budget they free can change which structure is chosen, hence which
auxiliaries become knowledge, and a later task can be lost."""
from .search import enum_first
from . import supply


def ops(t):
    return 0 if isinstance(t, str) else 1 + sum(ops(c) for c in t[1:])


def ssize(st):
    if st[0] == "T":
        return ops(st[1]) + (0 if st[2] is None else 1)
    return 1 + (0 if st[2] is None else 1) + ssize(st[3][1])


def _note(ctx, k):
    b = ctx.stats.setdefault("bnb", {})
    b[k] = b.get(k, 0) + 1


def direct(tab, lib, cids, ctx, t_end, depth, limit=None):
    xs, ys, base = supply.observed(tab)
    if len(xs) < 5:
        return None
    zs = dict(supply.knowledge(lib, cids, xs, ctx))
    bnb = ctx.cfg.bnb
    tiny_cap = 2 if (not bnb or limit is None) else min(2, limit - 2)
    found = []
    for cid, zv in zs.items():
        if ctx.now() > t_end:
            break
        if tiny_cap < 0:
            _note(ctx, "tiny_skipped"); break
        prev, ctx.owner = ctx.owner, cid
        t = enum_first(dict(base, z=zv), ys, ctx, min(t_end, ctx.now() + 0.2), max_ops=tiny_cap, need=["z"], tag="tiny", depth=depth)
        ctx.owner = prev
        if t is not None:
            found.append(("T", t, cid))
    if found and min(ssize(f) for f in found) <= 1:
        return min(found, key=ssize)
    cap = None
    if bnb:
        ub = [ssize(f) for f in found] + ([limit] if limit is not None else [])
        cap = (min(ub) - 1) if ub else None
    if cap is not None and cap < 0:
        _note(ctx, "main_skipped"); t = None
    else:
        if cap is not None:
            _note(ctx, "main_capped")
        t = enum_first(base, ys, ctx, min(t_end, ctx.now() + max(0.2, (t_end - ctx.now()) / (1 + (1 if zs else 0)))), max_ops=cap, tag="main", depth=depth)
    if t is not None:
        found.append(("T", t, None))
    if not found:
        ccap = None if (not bnb or limit is None) else limit - 2
        for cid, zv in zs.items():
            if ctx.now() > t_end:
                break
            if ccap is not None and ccap < 0:
                _note(ctx, "concept_skipped"); break
            left = t_end - ctx.now()
            prev, ctx.owner = ctx.owner, cid
            t = enum_first(dict(base, z=zv), ys, ctx, ctx.now() + max(0.05, left / max(1, len(zs))), max_ops=ccap, need=["z"], tag="concept", depth=depth)
            ctx.owner = prev
            if t is not None:
                found.append(("T", t, cid)); break
    r = min(found, key=ssize) if found else None
    if bnb and limit is not None and r is not None and ssize(r) >= limit:
        _note(ctx, "violations")
    return r


def solve(tab, lib, cids, depth, arm, t_end, formed, ctx, limit=None, events=None):
    """events (separation contract, SEPARATION.md section 9): if a list is given at the top level, every improvement of the
    best structure appends (structure, its explained tables, work counter). Nothing is searched for it; without it the list of a replaced
    structure is dropped, as in AR58."""
    dmax = ctx.cfg.dmax
    bnb = ctx.cfg.bnb
    if bnb and limit is not None and limit <= 0:
        _note(ctx, "solve_skipped")
        return None
    s = direct(tab, lib, cids if arm != "FIX" else [], ctx, ctx.now() + (t_end - ctx.now()) / 2
               if arm in ("NOLAYER", "ML") and depth < (1 if arm == "NOLAYER" else dmax) else t_end, depth, limit if bnb else None)
    if events is not None and s is not None:
        events.append((s, [], ctx.apps[0]))
    if arm in ("FIX", "STD") or depth >= (1 if arm == "NOLAYER" else dmax) or (s is not None and ssize(s) <= 1):
        return s
    cands = supply.residuals(tab, lib, cids if arm == "ML" or (arm == "NOLAYER" and depth == 0) else [], ctx)
    best = s
    for q, cid, r in cands:
        if ctx.now() > t_end:
            break
        sub_limit = None
        if bnb:
            ub = ssize(best) if best is not None else limit
            if ub is not None:
                sub_limit = ub - 1 - (0 if cid is None else 1)
                if sub_limit <= 0:
                    _note(ctx, "residual_skipped"); continue
        sub_cids = cids if arm == "ML" else []
        sub_formed = []
        prev, ctx.owner = ctx.owner, (ctx.owner if cid is None else cid)
        sub = solve(r, lib, sub_cids, depth + 1, arm, t_end, sub_formed, ctx, sub_limit)
        ctx.owner = prev
        if sub is not None:
            cand = ("R", q, cid, (r, sub))
            if best is None or ssize(cand) < ssize(best):
                best = cand; chosen = sub_formed + [(r, sub)]
                if events is not None:
                    events.append((best, chosen, ctx.apps[0]))
    if best is not None and best[0] == "R":
        formed.extend(chosen)
    if bnb and limit is not None and best is not None and ssize(best) >= limit:
        _note(ctx, "violations")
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
