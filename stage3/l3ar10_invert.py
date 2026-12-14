"""AR10 A (contract, step 1, offline): finite-preimage inversion for invented constants (nat).

For K2 laws y = t(u, r) in which r occurs once (term size <= 3), the constant is derived from the observations:
S = intersection over the points of {c | t(u_i, c) = y_i}, computed by inverting the path from the root to r node by node
(the side subterms are r-free, so their values are known). A preimage is a finite set, ALL, or UNK (cannot be computed
exactly as a finite set, e.g. mod(r, a) = y). A context with UNK at some point is not decided (back to the existing search);
UNK is never taken as absence.
Usage: python3 l3ar10_invert.py   (diagnostic on the public nat tasks; compares with results/L3/ar9/A/ah2_scan.json)"""
import json, math, time
import loop2, loop3
import l3s5_axiom as X

CAP = 4096
ALL, UNK = ("all",), ("unk",)


def _fin(s):
    return ("fin", frozenset(s)) if len(s) <= CAP else UNK


def pre_unary(op, y):
    if op == "inc":
        return {y - 1} if y >= 1 else set()
    if op == "dec":
        return {0, 1} if y == 0 else {y + 1}
    if op == "dbl":
        return {y // 2} if y % 2 == 0 else set()
    if op == "half":
        return {2 * y, 2 * y + 1}
    if op == "sq":
        s = math.isqrt(y)
        return {s} if s * s == y else set()
    return None


def pre_binary(op, a, right, y):
    """preimage of y for r in op(a, r) (right=True) or op(r, a) (right=False); None = not a finite set"""
    if a is None:
        return set()
    if op == "add":
        return {y - a} if y >= a else set()
    if op == "mul":
        if a == 0:
            return "all" if y == 0 else set()
        return {y // a} if y % a == 0 else set()
    if op == "max":
        return {y} if y > a else (set(range(a + 1)) if y == a else set())
    if op == "min":
        return {y} if y < a else (None if y == a else set())
    if op == "sub":
        if not right:                                   # max(0, r - a) = y
            return {y + a} if y > 0 else set(range(a + 1))
        if y > 0:                                       # max(0, a - r) = y
            return {a - y} if a - y >= 0 else set()
        return None                                     # every r >= a
    if op == "div":
        if not right:                                   # r // a = y
            return set(range(y * a, y * a + a)) if a > 0 else set()
        if y == 0:
            return None                                 # every r > a
        lo, hi = a // (y + 1), a // y
        return {r for r in range(lo + 1, hi + 1) if r > 0 and a // r == y}
    if op == "mod":
        if not right:
            return None if a > 0 else set()             # r = y (mod a): infinite
        if a < y:
            return set()
        if a == y:
            return None                                 # every r > a
        d = a - y
        return {r for r in range(y + 1, d + 1) if d % r == 0}
    return None


def preimage(nodes, y):
    """nodes = path from the root: ("U", op) or ("B", op, side value, right). Returns ("fin", set) / ALL / UNK"""
    Y = {y}
    for i, nd in enumerate(nodes):
        nxt = set()
        for v in Y:
            p = pre_unary(nd[1], v) if nd[0] == "U" else pre_binary(nd[1], nd[2], nd[3], v)
            if p is None:
                return UNK
            if p == "all":
                return ALL if i == len(nodes) - 1 else UNK
            nxt |= p
            if len(nxt) > CAP:
                return UNK
        Y = nxt
    return _fin(Y)


def contexts(sides, budget):
    """paths root -> r of total size <= budget; sides[k] = r-free side vectors of size k (on the points)"""
    yield []                                            # t = r
    if budget <= 0:
        return
    for op in loop2.UNARY:
        for rest in contexts(sides, budget - 1):
            yield [("U", op, None)] + rest
    for op in loop2.BINARY:
        for k in range(0, budget):
            for sv in sides.get(k, []):
                for right in (True, False):
                    for rest in contexts(sides, budget - 1 - k):
                        yield [("B", op, sv, right)] + rest


def derive(xs, ys, budget=3):
    """candidate constants of K2 laws with r once: (finite union, contexts decided, contexts UNK, ALL contexts)"""
    sides = {}
    for t, s, v in X.enum_terms([("x", tuple(xs))], lambda t, i: X.ev_x(t, xs[i]), budget - 1):
        sides.setdefault(s, []).append(v)
    out, dec, unk, alls = set(), 0, 0, 0
    for ctx in contexts(sides, budget):
        S = None
        undecided = False
        for i, y in enumerate(ys):
            nodes = [(n[0], n[1], n[2][i] if n[0] == "B" else None, n[3] if n[0] == "B" else None) for n in ctx]
            p = preimage(nodes, y)
            if p is UNK:
                undecided = True
                break
            if p is ALL:
                continue
            S = set(p[1]) if S is None else S & p[1]
            if not S:
                break
        if undecided:
            unk += 1
            continue
        dec += 1
        if S is None:
            alls += 1
        else:
            out |= S
    return out, dec, unk, alls


def main():
    loop3.set_dom("nat"); X.STREAMS = X.LISTS = None
    import l3ar_harness as H
    scan = {r["task"]: r for r in json.load(open("results/L3/ar9/A/ah2_scan.json"))}
    rows = []
    for which in ("eval1", "probe", "attention", "memory"):
        for t in H.public_tasks(which):
            if t.form != "regular" or t.domain != "nat":
                continue
            fit = t._fit(); xs = [x for x, _ in fit]; ys = [y for _, y in fit]
            t0 = time.process_time()
            D, dec, unk, alls = derive(xs, ys)
            cpu = time.process_time() - t0
            sc = scan.get(t.name, {})
            rows.append({"task": t.name, "derived_0_300": sorted(c for c in D if c <= 300)[:20], "derived_n": len(D),
                         "contexts_decided": dec, "contexts_unk": unk, "contexts_all": alls, "cpu": round(cpu, 3),
                         "scan_K2K4_on_invented": sc.get("screen_pass_invented"), "full_has_law": sc.get("full_has_law"),
                         "cpu_invent_ar9": sc.get("cpu_invent")})
            print(json.dumps(rows[-1]), flush=True)
    json.dump(rows, open("results/L3/ar10/invert_diag.json", "w"), indent=1)


if __name__ == "__main__":
    main()
