"""AR59b (contract results/L3/L3_AR59B_CONTRACT.md): the same construction principle on an external heterogeneous
domain, lists (BIG-bench list_functions, Rule et al.). No new operation beyond the list structure itself.

Language (all existing except the list's own constructor/destructor and literal atoms, stated in the contract):
  list ops  loop2.LIST minus the alphabet-specific inc: rev sort tail init evens odds rotl rotr dup dedup head last; cat il
  nat ops   the AR55 substrate: inc dec dbl half sq; add sub mul div mod max min
  list structure  hd (first element), cons (element, list) -- the list analogue of n-1 / successor
  atoms     xs (the input), nil, literals 0..9
Structures over a task's examples (fit = examples 0-15, judged = 16-31):
  D  y = t(xs)                                   direct relation (bottom-up enumeration, observational equivalence)
  F  y(()) = (), y(h:t) = R(h, y(t))             well-founded self-reference on the structural predecessor (tail)
  C  y = S(q(xs))                                residual: the structure not explained by q; S solved on {q(x) -> y}
  P  y = cat(q(xs), S(xs)) / cat(S(xs), q(xs))   residual: the part of y not explained by the prefix/suffix q
Arms: FIX (D) / STD (D + F, the same-language synthesizer without decomposition) / RES (STD + C, P; depth <= 2) /
RES_RETAIN (RES + solved task functions kept as unary operations; window 30, promotion at 2 uses).
Usage: python3 l3lst.py run <split> <arm> <outdir>"""
import json, os, random, sys, time
import loop2, loop3

CPU, W, DMAX = 30.0, 30, 2
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results/L3/ar59")
loop3.set_dom("nat")
NAT_U, NAT_B = dict(loop2.UNARY), dict(loop2.BINARY)
LIST_U = {k: v for k, v in loop2.LIST["U"].items() if k != "inc"}
LIST_B = dict(loop2.LIST["B"])
BIGL, BIGN = 60, 10 ** 6
LITS = {str(k): k for k in range(10)}


def isl(v):
    return isinstance(v, tuple)


def apply(op, a, b=None, lib=None):
    try:
        if b is None:
            if op == "hd":
                return a[0] if isl(a) and a else None
            if op in LIST_U:
                return LIST_U[op](a) if isl(a) else None
            if op in NAT_U:
                return NAT_U[op](a) if not isl(a) else None
            if lib is not None and op in lib:
                return lib[op](a) if isl(a) else None
            return None
        if op == "cons":
            return (a,) + b if (not isl(a) and isl(b)) else None
        if op in LIST_B:
            return LIST_B[op](a, b) if isl(a) and isl(b) else None
        if op in NAT_B:
            return NAT_B[op](a, b) if not isl(a) and not isl(b) else None
    except Exception:
        return None
    return None


def ok_val(v):
    if v is None:
        return False
    if isl(v):
        return len(v) <= BIGL and all(not isl(e) for e in v)
    return 0 <= v <= BIGN


def ev(t, env, lib):
    if isinstance(t, str):
        return env[t] if t in env else LITS.get(t, () if t == "nil" else None)
    a = ev(t[1], env, lib)
    if a is None:
        return None
    if len(t) == 2:
        return apply(t[0], a, lib=lib)
    b = ev(t[2], env, lib)
    return None if b is None else apply(t[0], a, b, lib)


def nops(t):
    return 0 if isinstance(t, str) else 1 + sum(nops(c) for c in t[1:])


def bank(leaves, t_end, lib, max_ops=6, target=None):
    """bottom-up enumeration with observational equivalence over vectors (one value per example).
    leaves: name -> vector. Returns (found term or None, levels) where levels[s] = [(vec, term)]"""
    uops = ["hd"] + list(LIST_U) + list(NAT_U) + sorted(lib or {})
    bops = ["cons"] + list(LIST_B) + list(NAT_B)
    seen, lv = {}, {0: []}
    for name, v in leaves.items():
        if v not in seen and all(ok_val(e) for e in v):
            seen[v] = name; lv[0].append((v, name))
    if target is not None and target in seen:
        return seen[target], lv
    for s in range(1, max_ops + 1):
        lv[s] = []
        def add(v, t):
            if v in seen or not all(ok_val(e) for e in v):
                return None
            seen[v] = t; lv[s].append((v, t))
            return t if v == target else None
        for v, t in lv[s - 1]:
            for op in uops:
                w = tuple(apply(op, e, lib=lib) for e in v)
                if add(w, (op, t)) is not None:
                    return (op, t), lv
            if time.process_time() > t_end:
                return None, lv
        for i in range(s):
            for va, ta in lv[i]:
                if time.process_time() > t_end:
                    return None, lv
                for vb, tb in lv[s - 1 - i]:
                    for op in bops:
                        w = tuple(apply(op, a, b, lib) for a, b in zip(va, vb))
                        if add(w, (op, ta, tb)) is not None:
                            return (op, ta, tb), lv
        if len(seen) > 400000:
            break
    return None, lv


BASES = ((), (0,), (1,))          # the recursion's base value: a term of size <= 1 (nil, cons(0, nil), cons(1, nil))


def run_fold(R, xs, lib, base=()):
    Y = base
    for h in reversed(xs):
        Y = ev(R, {"h": h, "Y": Y}, lib)
        if Y is None or not isl(Y) or len(Y) > BIGL:
            return None
    return Y


def fold(ex, t_end, lib, max_ops=4):
    """smallest R (containing Y) with y(h:t) = R(h, y(t)), y(()) = (). Subterms are merged by values on probe pairs
    (heuristic observational equivalence); each list-typed candidate is checked by unfolding on every example"""
    r = random.Random(0)
    hs = [e for x, y in ex for e in x] or [0]
    Ys = [y[k:] for x, y in ex for k in range(len(y) + 1)] + [()]
    probes = [(r.choice(hs), r.choice(Ys)) for _ in range(24)]
    leaves = {"h": tuple(p[0] for p in probes), "Y": tuple(p[1] for p in probes)}
    leaves.update({k: tuple(v for _ in probes) for k, v in LITS.items()})
    leaves["nil"] = tuple(() for _ in probes)
    uops = ["hd"] + list(LIST_U) + list(NAT_U) + sorted(lib or {})
    bops = ["cons"] + list(LIST_B) + list(NAT_B)
    seen, lv = {}, {0: []}
    for name, v in leaves.items():
        if v not in seen:
            seen[v] = name; lv[0].append((v, name))
    def check(t):
        if "'Y'" not in repr(t) and t != "Y":
            return None
        for b in BASES:
            if all(run_fold(t, x, lib, b) == y for x, y in ex):
                return (t, b)
        return None
    for v, t in lv[0]:
        if all(isl(e) for e in v) and check(t):
            return check(t)
    for s in range(1, max_ops + 1):
        lv[s] = []
        cands = []
        for v, t in lv[s - 1]:
            for op in uops:
                w = tuple(None if e is None else apply(op, e, lib=lib) for e in v)
                if w in seen or all(e is None for e in w) or not all(e is None or ok_val(e) for e in w):
                    continue
                seen[w] = (op, t); lv[s].append((w, (op, t)))
                if all(e is None or isl(e) for e in w):
                    c = check((op, t))
                    if c:
                        return c
            if time.process_time() > t_end:
                return None
        for i in range(s):
            for va, ta in lv[i]:
                if time.process_time() > t_end:
                    return None
                for vb, tb in lv[s - 1 - i]:
                    for op in bops:
                        w = tuple(None if a is None or b is None else apply(op, a, b, lib) for a, b in zip(va, vb))
                        if w in seen or all(e is None for e in w) or not all(e is None or ok_val(e) for e in w):
                            continue
                        seen[w] = (op, ta, tb); lv[s].append((w, (op, ta, tb)))
                        if all(e is None or isl(e) for e in w):
                            c = check((op, ta, tb))
                            if c:
                                return c
    return None


# ---------------------------------------------------------------- structures
def size(st):
    k = st[0]
    if k == "D":
        return nops(st[1])
    if k == "F":
        return 1 + nops(st[1][0]) + (0 if st[1][1] == () else 1)
    if k == "C":
        return 1 + nops(st[1]) + size(st[2])
    return 1 + nops(st[2]) + size(st[3])


def run_st(st, x, lib):
    k = st[0]
    if k == "D":
        return ev(st[1], {"xs": x}, lib)
    if k == "F":
        return run_fold(st[1][0], x, lib, st[1][1])
    if k == "C":
        q = ev(st[1], {"xs": x}, lib)
        return None if q is None else run_st(st[2], q, lib)
    side, q, sub = st[1], ev(st[2], {"xs": x}, lib), run_st(st[3], x, lib)
    if q is None or sub is None or not isl(q) or not isl(sub):
        return None
    return q + sub if side == "pre" else sub + q


def show(st):
    k = st[0]
    if k == "D":
        return f"D[{st[1]!r}]"
    if k == "F":
        return f"F[{st[1]!r}]"
    if k == "C":
        return f"C[{st[1]!r} -> {show(st[2])}]"
    return f"P[{st[1]} {st[2]!r} + {show(st[3])}]"


def solve(ex, lib, arm, depth, t_end):
    xs = tuple(x for x, y in ex)
    ys = tuple(y for x, y in ex)
    leaves = {"xs": xs, "nil": tuple(() for _ in ex)}
    leaves.update({k: tuple(v for _ in ex) for k, v in LITS.items()})
    left = t_end - time.process_time()
    share = 1.0 if arm == "FIX" else (0.5 if arm == "STD" else 1 / 3)
    t_d = time.process_time() + left * share
    d, lv = bank(leaves, t_d, lib, target=ys)
    found = [("D", d)] if d is not None else []
    if arm == "FIX" or (found and size(found[0]) <= 2):
        return found[0] if found else None
    t_f = time.process_time() + (left * share if arm != "STD" else t_end - time.process_time())
    f = fold(ex, min(t_end, t_f), lib)
    if f is not None:
        found.append(("F", f))
    if found:                                    # residual only on failure evidence (no direct or recursive relation)
        return min(found, key=size)
    if arm in ("RES", "RES_RETAIN") and depth < DMAX:
        qs = [(v, t) for s in (1, 2) for v, t in lv.get(s, []) if all(isl(e) for e in v)]
        qs.sort(key=lambda q: nops(q[1]))
        qs = qs[:12]
        for k, (v, t) in enumerate(qs):
            if time.process_time() > t_end:
                break
            t_q = time.process_time() + (t_end - time.process_time()) / (len(qs) - k)
            best = min((size(s) for s in found), default=99)
            if 1 + nops(t) + 1 >= best:
                continue
            m = {}
            if all(m.setdefault(a, y) == y for a, y in zip(v, ys)) and len(set(v)) >= 4:
                sub = solve(list(zip(v, ys)), lib, arm, depth + 1, t_q)
                if sub is not None:
                    found.append(("C", t, sub))
            for side in ("pre", "suf"):
                if side == "pre":
                    okp = all(y[:len(q)] == q for q, y in zip(v, ys))
                    rest = [y[len(q):] for q, y in zip(v, ys)]
                else:
                    okp = all(len(q) <= len(y) and y[len(y) - len(q):] == q for q, y in zip(v, ys))
                    rest = [y[:len(y) - len(q)] for q, y in zip(v, ys)]
                if okp and sum(1 for q in v if q) >= len(v) // 2 and any(rest):
                    sub = solve(list(zip(xs, rest)), lib, arm, depth + 1, t_q)
                    if sub is not None:
                        found.append(("P", side, t, sub))
    return min(found, key=size) if found else None


def parse(s):
    v = json.loads(s)
    return tuple(v) if isinstance(v, list) else (v,)


def run(split, arm, outdir):
    sp = json.load(open(os.path.join(OUT, "LISTFN_SPLIT.json")))
    ids = sp[split]
    lib, meta, rows = {}, {}, []
    for i, cid in enumerate(ids):
        d = json.load(open(os.path.join(OUT, "listfn", cid + ".json")))
        exs = [(parse(e["input"]), parse(e["target"])) for e in d["examples"]]
        fit, judged = exs[:16], exs[16:32]
        act = {k: lib[k] for k in meta if meta[k]["promoted"] or i - meta[k]["last"] <= W} if arm == "RES_RETAIN" else {}
        t0 = time.process_time()
        st = solve(fit, act, arm, 0, t0 + CPU)
        cpu = time.process_time() - t0
        verdict = "UNSOLVED"
        if st is not None:
            verdict = "VERIFIED" if all(run_st(st, x, act) == y for x, y in judged) else "WRONG"
            if arm == "RES_RETAIN":
                for k in act:
                    if f"'{k}'" in repr(st):
                        meta[k]["last"] = i; meta[k]["uses"] += 1
                        meta[k]["promoted"] = meta[k]["uses"] >= 2
                if verdict != "UNSOLVED":
                    name = "L" + cid
                    lib[name] = (lambda st, lib_: lambda x: run_st(st, x, lib_))(st, dict(act))
                    meta[name] = {"last": i, "uses": 0, "promoted": False}
        rows.append({"i": i, "id": cid, "verdict": verdict, "cpu": round(cpu, 3), "struct": show(st) if st else None,
                     "kind": st[0] if st else None, "size": size(st) if st else None})
        print(split, arm, i, cid, verdict, round(cpu, 2), rows[-1]["struct"], flush=True)
    os.makedirs(outdir, exist_ok=True)
    json.dump({"rows": rows}, open(os.path.join(outdir, f"{split}_{arm}.json"), "w"), indent=1)


if __name__ == "__main__":
    run(sys.argv[2], sys.argv[3], sys.argv[4])
