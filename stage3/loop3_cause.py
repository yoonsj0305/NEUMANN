"""Cause separation for unresolved failure states (directive 2026-12-09, point 4). Diagnostic only: the generic
schemas below are hypotheses about WHAT IS MISSING, tested for falsification; they are not claimed as capability.

  H_search   more budget in the current language (forward solver, fix proposals) -- 10x the cap
  H_expr     exhaustive enumeration against all labeled pairs (train+test+valid): no program of size <= s agrees
             (bounded proof); with and without fix(g), |g| <= 3
  H_rec      generic self-reference: y(x) = F(x, y(h(x))) for h a substrate operator that converges under iteration,
             base case y at h's fixed point; F searched among two-variable programs (size <= 4); observations at h(x)
             obtained by querying the phenomenon (counted)
  H_cond     generic branch: a(x) if p(x) == q(x) else b(x), a, b, p, q small substrate programs (size <= 3)
Every candidate is checked on the final range and on an audit set excluding observed inputs.
"""
import json, sys, time, random, resource
import loop2, loop3, loop3_suite as S, loop3_seed as SS, loop3_express as EX
from loop2 import safe

loop2.solve = lambda task, voc, inv, b, cs: SS.solve_seeded(task, voc, inv, b, cs, [])


def audit_set(dom, seed, observed):
    import loop3_ri3 as R3
    return [u for u in R3.audit_inputs(dom, seed) if u not in observed]


def check(fn, task, ref, A):
    for part in ("train", "test", "valid", "final"):
        for x, y in task[part]:
            if fn(x) != y:
                return False, f"{part}:{repr(x)[:40]}"
    for u in A:
        try:
            yy = ref(u)
        except Exception:
            continue
        if fn(u) != yy:
            return False, f"audit:{repr(u)[:40]}"
    return True, None


def small(vocab, inv, xs, k):
    """distinct one-argument programs (size <= k) with their value tuples on xs"""
    by = {0: [("x", tuple(xs))]}
    seen = {tuple(xs)}
    out = list(by[0])
    for s in range(1, k + 1):
        cur = []
        for op in vocab:
            for p, v in by[s - 1]:
                nv = tuple(safe((op, "x"), a, inv) for a in v)
                if any(t is None for t in nv) or nv in seen:
                    continue
                seen.add(nv); cur.append(((op, p), nv))
        for op in loop2.BINARY:
            for s1 in range(0, s):
                for p, v in by[s1]:
                    for q, w in by[s - 1 - s1]:
                        try:
                            nv = tuple(loop2.BINARY[op](a, b) for a, b in zip(v, w))
                        except Exception:
                            continue
                        if any(t is None or loop2.DOM["big"](t) for t in nv) or nv in seen:
                            continue
                        seen.add(nv); cur.append(((op, p, q), nv))
        by[s] = cur
        out += cur
    return out


def terms2(xs, rs, k, cap=400000):
    """two-variable terms F(x, r) (leaves x, r), size <= k, distinct by value on the paired examples"""
    leaves = [("x", tuple(xs)), ("r", tuple(rs))]
    by = {0: leaves}
    seen = {v for _, v in leaves}
    out = list(leaves)
    n = 0
    for s in range(1, k + 1):
        cur = []
        for op in loop2.UNARY:
            for p, v in by[s - 1]:
                nv = tuple(safe((op, "x"), a, []) for a in v)
                n += 1
                if n > cap:
                    by[s] = cur
                    return out + cur
                if any(t is None for t in nv) or nv in seen:
                    continue
                seen.add(nv); cur.append(((op, p), nv))
        for op in loop2.BINARY:
            for s1 in range(0, s):
                for p, v in by[s1]:
                    for q, w in by[s - 1 - s1]:
                        n += 1
                        if n > cap:                      # a real cap on attempts (checked before any skip)
                            by[s] = cur
                            return out + cur
                        try:
                            nv = tuple(loop2.BINARY[op](a, b) for a, b in zip(v, w))
                        except Exception:
                            continue
                        if any(t is None or loop2.DOM["big"](t) for t in nv) or nv in seen:
                            continue
                        seen.add(nv); cur.append(((op, p, q), nv))
        by[s] = cur
        out += cur
    return out


def ev2(t, x, r):
    if t == "x":
        return x
    if t == "r":
        return r
    try:
        if len(t) == 2:
            a = ev2(t[1], x, r)
            return None if a is None else loop2.UNARY[t[0]](a)
        a, b = ev2(t[1], x, r), ev2(t[2], x, r)
        return None if a is None or b is None else loop2.BINARY[t[0]](a, b)
    except Exception:
        return None


def h_rec(task, ref, A, q):
    pairs = task["train"] + task["test"] + task["valid"]
    found = []
    for hname, h in loop2.UNARY.items():
        def fixpt(u):
            for _ in range(200):
                w = h(u)
                if w is None or loop2.DOM["big"](w):     # diverging operator (e.g. sq): no fixed point
                    return None
                if w == u:
                    return u
                u = w
            return None
        if any(fixpt(x) is None for x, _ in pairs) or all(h(x) == x for x, _ in pairs):
            continue
        sub = [(x, y) for x, y in pairs if h(x) != x]
        rs = []
        for x, _ in sub:
            q["n"] += 1
            rs.append(ref(h(x)))                      # observation of the phenomenon at h(x)
        xs = [x for x, _ in sub]
        target = tuple(y for _, y in sub)
        for t, v in terms2(xs, rs, 4):
            if v != target or t in ("x", "r"):
                continue
            base = {}

            def rec(u, depth=0):
                if depth > 400:
                    return None
                w = h(u)
                if w == u:
                    if u not in base:
                        q["n"] += 1
                        base[u] = ref(u)              # base case observed at the fixed point
                    return base[u]
                r = rec(w, depth + 1)
                return None if r is None else ev2(t, u, r)
            ok, why = check(rec, task, ref, A)
            found.append({"h": hname, "F": repr(t), "exact": ok, "fail": why})
            if ok:
                return found
    return found


def h_cond(task, ref, A, vocab):
    pairs = task["train"] + task["test"] + task["valid"]
    xs = [x for x, _ in pairs]
    ys = tuple(y for _, y in pairs)
    P = small(vocab, [], xs, 3)
    ALL = (1 << len(xs)) - 1
    match = []
    for p, v in P:
        m = 0
        for j in range(len(xs)):
            if v[j] == ys[j]:
                m |= 1 << j
        if m:
            match.append((p, m))
    eqs = {}
    for i1 in range(len(P)):
        p1, v1 = P[i1]
        for i2 in range(i1 + 1, len(P)):
            p2, v2 = P[i2]
            e = 0
            for j in range(len(xs)):
                if v1[j] == v2[j]:
                    e |= 1 << j
            if e not in eqs and e not in (0, ALL):
                eqs[e] = (p1, p2)
    out = []
    for a, ma in match:
        for b, mb in match:
            if ma | mb != ALL or a == b:
                continue
            need1, need0 = ma & ~mb, mb & ~ma
            for e, (p1, p2) in eqs.items():
                if need1 & ~e or need0 & e:
                    continue
                fn = lambda u, a=a, b=b, p1=p1, p2=p2: safe(a, u, []) if safe(p1, u, []) == safe(p2, u, []) else safe(b, u, [])
                ok, why = check(fn, task, ref, A)
                out.append({"a": repr(a), "b": repr(b), "p": repr(p1), "q": repr(p2), "exact": ok, "fail": why})
                if ok:
                    return out
                break
            if len(out) > 200:
                return out
    return out


if __name__ == "__main__":
    dom, fam, seed, out = sys.argv[1:5]
    resource.setrlimit(resource.RLIMIT_AS, (2 * 2 ** 30, 2 * 2 ** 30))
    loop3.set_dom(dom)
    ref = S.FAMILIES[dom][fam]
    task = S.make_task(loop2.DOM, ref, f"{seed}:{fam}")
    observed = {x for p in ("train", "test", "valid") for x, _ in task[p]}
    A = audit_set(dom, seed, observed)
    res = {"domain": dom, "family": fam, "seed": seed}
    q = {"n": 0}
    for name in ("H_rec", "H_cond", "H_expr", "H_search"):
        t0 = time.process_time()
        try:
            if name == "H_rec":
                r = h_rec(task, ref, A, q)
                res[name] = {"exact": any(c["exact"] for c in r), "candidates": r[:6], "queries": q["n"]}
            elif name == "H_cond":
                r = h_cond(task, ref, A, list(loop2.UNARY))
                res[name] = {"exact": any(c["exact"] for c in r), "candidates": r[-3:], "n_candidates": len(r)}
            elif name == "H_expr":
                r1 = EX.exhaustive(task, list(loop2.UNARY), [], 300)
                res[name] = {"no_fix": {k: r1.get(k) for k in ("found", "size", "complete_size")}}
            elif name == "H_search":
                rp = random.Random("p"); probes = [loop2.DOM["inp"]["probe"](rp) for _ in range(30)]
                reg = {}
                props = [loop3.register_fix(g, [], reg) for g in loop3.small_programs(list(loop2.UNARY), [], probes)
                         if all(safe(g, y, []) == y for _, y in task["train"]) and any(safe(g, x, []) != x for x, _ in task["train"])]
                voc = list(loop2.UNARY) + props
                prog, nodes = loop2.solve(task, voc, [], 4800000, {o: 2 for o in voc + list(loop2.BINARY)})
                ok = prog is not None and check(lambda u: safe(prog, u, []), task, ref, A)[0]
                res[name] = {"found": prog is not None, "exact": ok, "nodes": nodes, "prog": repr(prog)[:120]}
        except MemoryError:
            res[name] = {"stopped": "memory (2 GiB)"}
        res[name]["cpu"] = round(time.process_time() - t0, 1)
        json.dump(res, open(out, "w"), indent=1, default=str)
        print(name, json.dumps(res[name], default=str)[:300], flush=True)
