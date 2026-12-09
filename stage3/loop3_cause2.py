"""Cause separation, follow-up hypothesis (directive 2026-12-09, point 4).

H_reccond  composition of the two generic schemas of loop3_cause.py (no new primitive):
           y(x) = A(x, r) if P(x, r) == Q(x, r) else B(x, r),  r = y(h(x)),  h a converging substrate operator,
           base case observed at h's fixed point; A, B, P, Q two-variable terms (size <= 2).
Tested only on families where H_rec, H_cond, H_search and H_expr all failed. Observations at h(x) are queries (counted).

H_rec_closure  H_rec of loop3_cause.py with one correction: the examples for F are taken over the CLOSURE of the
           labeled inputs under h (x, h x, h^2 x, ... up to h's fixed point), every point queried and counted.
           Reason: loop3_cause.py fits F on (x, y(h x)) for the labeled x only and deduplicates terms by value there,
           so a term that agrees on those x but fails at a trajectory point (e.g. mod(x, half x) at x = 1) can shadow
           the correct one (popcount dev2/dev3 false negatives). The same closure is used by H_reccond.
"""
import json, sys, time, resource
import loop2, loop3, loop3_suite as S
import loop3_cause as C


def closure_examples(pairs, h, ref, q):
    """(u, y(u), y(h u)) for every non-fixed point u on the h-trajectories of the labeled inputs; queries counted"""
    obs = dict(pairs)
    def Y(u):
        if u not in obs:
            q["n"] += 1
            obs[u] = ref(u)
        return obs[u]
    pts, seen = [], set()
    for x, _ in pairs:
        u = x
        while u not in seen:
            seen.add(u)
            w = h(u)
            if w == u:
                break
            pts.append(u)
            u = w
    return pts, tuple(Y(u) for u in pts), [Y(h(u)) for u in pts]


def h_rec_closure(task, ref, A, q, k=4):
    pairs = task["train"] + task["test"] + task["valid"]
    found = []
    for hname, h in loop2.UNARY.items():
        def fixpt(u):
            for _ in range(200):
                w = h(u)
                if w is None or loop2.DOM["big"](w):
                    return None
                if w == u:
                    return u
                u = w
            return None
        if any(fixpt(x) is None for x, _ in pairs) or all(h(x) == x for x, _ in pairs):
            continue
        xs, ys, rs = closure_examples(pairs, h, ref, q)
        for t, v in C.terms2(xs, rs, k):
            if v != ys or t in ("x", "r"):
                continue
            base = {}
            def rec(u, depth=0, t=t):
                if depth > 400:
                    return None
                w = h(u)
                if w == u:
                    if u not in base:
                        q["n"] += 1
                        base[u] = ref(u)
                    return base[u]
                r = rec(w, depth + 1)
                return None if r is None else C.ev2(t, u, r)
            ok, why = C.check(rec, task, ref, A)
            found.append({"h": hname, "F": repr(t), "exact": ok, "fail": why})
            if ok:
                return found
    return found


def h_reccond(task, ref, A, q, k=2):
    pairs = task["train"] + task["test"] + task["valid"]
    out = []
    for hname, h in loop2.UNARY.items():
        def fixpt(u):
            for _ in range(200):
                w = h(u)
                if w is None or loop2.DOM["big"](w):
                    return None
                if w == u:
                    return u
                u = w
            return None
        if any(fixpt(x) is None for x, _ in pairs) or all(h(x) == x for x, _ in pairs):
            continue
        xs, ys, rs = closure_examples(pairs, h, ref, q)
        T = C.terms2(xs, rs, k)
        ALL = (1 << len(xs)) - 1
        match = []
        for t, v in T:
            m = 0
            for j in range(len(xs)):
                if v[j] == ys[j]:
                    m |= 1 << j
            if m:
                match.append((t, m))
        eqs = {}
        for i1 in range(len(T)):
            for i2 in range(i1 + 1, len(T)):
                e = 0
                for j in range(len(xs)):
                    if T[i1][1][j] == T[i2][1][j]:
                        e |= 1 << j
                if e not in eqs and e not in (0, ALL):
                    eqs[e] = (T[i1][0], T[i2][0])
        for a, ma in match:
            for b, mb in match:
                if ma | mb != ALL or a == b:
                    continue
                need1, need0 = ma & ~mb, mb & ~ma
                for e, (p1, p2) in eqs.items():
                    if need1 & ~e or need0 & e:
                        continue
                    base = {}

                    def rec(u, depth=0, a=a, b=b, p1=p1, p2=p2):
                        if depth > 400:
                            return None
                        w = h(u)
                        if w == u:
                            if u not in base:
                                q["n"] += 1
                                base[u] = ref(u)
                            return base[u]
                        r = rec(w, depth + 1)
                        if r is None:
                            return None
                        return C.ev2(a, u, r) if C.ev2(p1, u, r) == C.ev2(p2, u, r) else C.ev2(b, u, r)
                    ok, why = C.check(rec, task, ref, A)
                    out.append({"h": hname, "a": repr(a), "b": repr(b), "p": repr(p1), "q": repr(p2), "exact": ok, "fail": why})
                    if ok:
                        return out
                    break
                if len(out) > 200:
                    return out
    return out


if __name__ == "__main__":
    dom, fam, seed, outp = sys.argv[1:5]
    resource.setrlimit(resource.RLIMIT_AS, (2 * 2 ** 30, 2 * 2 ** 30))
    loop3.set_dom(dom)
    ref = S.FAMILIES[dom][fam]
    task = S.make_task(loop2.DOM, ref, f"{seed}:{fam}")
    observed = {x for p in ("train", "test", "valid") for x, _ in task[p]}
    A = C.audit_set(dom, seed, observed)
    res = {"domain": dom, "family": fam, "seed": seed}
    for name, fn in (("H_rec_closure", h_rec_closure), ("H_reccond", h_reccond)):
        q = {"n": 0}
        t0 = time.process_time()
        try:
            r = fn(task, ref, A, q)
            res[name] = {"exact": any(c["exact"] for c in r), "candidates": r[-3:], "n_candidates": len(r), "queries": q["n"]}
        except MemoryError:
            res[name] = {"stopped": "memory (2 GiB)"}
        res[name]["cpu"] = round(time.process_time() - t0, 1)
        json.dump(res, open(outp, "w"), indent=1)
        print(name, json.dumps(res[name])[:400], flush=True)
        if res[name].get("exact"):
            break
