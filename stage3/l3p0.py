"""AR57 P0 (contract results/L3/L3_AR57_CONTRACT.md): which representation reproduces aggregate-like tables, under the same
size horizon and CPU per table. Analysis only; nothing here is used by the engine.

Representations (total operations of the definition <= H = 5):
  A  unary self-reference      K(n) = R(n, K(n-1), K(n-2), K(n-3))       R over {n, r1, r2, r3}, ops(R) <= 5
  B  parameterized recursion    G(n,0) = e, G(n,k) = R(n, k, G(n,k-1)),  K(n) = G(n, n)
                                R over {n, k, r}, ops(R) <= 5, e in {0, 1}
  C  bounded fold               K(n) = e (+) h(n,1) (+) ... (+) h(n,n)
                                (+) one binary operation (counts 1), h over {n, k}, ops(h) <= 4, e in {0, 1}
C is the special case R = (+)(r, h(n, k)) of B. Candidate terms are deduplicated by their values on a fixed sample of
leaf tuples (observational equivalence on a sample: a heuristic for B and C, recorded as such); A uses the AR56
enumerator (complete on the examples). A table counts as reproduced when a structure found from the first 16 values
reproduces all 40 values.
Targets: the 37 sequences AR56 classified as not expressible in L_A (size <= 5), and their first differences where all
40 differences are >= 0. Usage: python3 l3p0.py <outdir>"""
import json, os, random, sys, time
import loop2, loop3

H, CPU = 5, 60.0
HERE = os.path.dirname(os.path.abspath(__file__))


def big(v):
    return v is None or loop2.DOM["big"](v)


def ev(t, env):
    if isinstance(t, str):
        return env[t]
    a = ev(t[1], env)
    if a is None:
        return None
    try:
        v = loop2.UNARY[t[0]](a) if len(t) == 2 else (lambda b: None if b is None else loop2.BINARY[t[0]](a, b))(ev(t[2], env))
    except Exception:
        return None
    return None if big(v) else v


def size(t):
    return 0 if isinstance(t, str) else 1 + sum(size(c) for c in t[1:])


def terms(leaves, max_ops, sample, t_end):
    """terms by increasing size, one per value vector on the sample of leaf tuples"""
    U, B = list(loop2.UNARY.items()), list(loop2.BINARY.items())
    seen, lv = {}, {0: []}
    for name in leaves:
        v = tuple(s[name] for s in sample)
        if v not in seen:
            seen[v] = name; lv[0].append(v); yield name
    for s in range(1, max_ops + 1):
        cur = {}
        def put(w, t):
            if w not in seen and w not in cur:
                cur[w] = t; return True
            return False
        for v in lv[s - 1]:
            t = seen[v]
            for name, op in U:
                try:
                    w = tuple(None if a is None else op(a) for a in v)
                except Exception:
                    continue
                if all(b is not None and not big(b) for b in w) and put(w, (name, t)):
                    yield cur[w]
            if time.process_time() > t_end:
                return
        for a in range(0, s):
            for v1 in lv[a]:
                t1 = seen[v1]
                for v2 in lv[s - 1 - a]:
                    t2 = seen[v2]
                    for name, op in B:
                        try:
                            w = tuple(op(p, q) for p, q in zip(v1, v2))
                        except Exception:
                            continue
                        if all(b is not None and not big(b) for b in w) and put(w, (name, t1, t2)):
                            yield cur[w]
                if time.process_time() > t_end:
                    return
        seen.update(cur); lv[s] = list(cur)


def sample_nk(r):
    out = []
    for _ in range(48):
        n = r.randint(1, 40); out.append({"n": n, "k": r.randint(1, n), "r": r.randint(0, 3000)})
    return out


def eval_B(R, e, n):
    g = e
    for k in range(1, n + 1):
        g = ev(R, {"n": n, "k": k, "r": g})
        if g is None:
            return None
    return g


def eval_C(h, op, e, n):
    acc = e
    f = loop2.BINARY[op]
    for k in range(1, n + 1):
        v = ev(h, {"n": n, "k": k})
        if v is None:
            return None
        try:
            acc = f(acc, v)
        except Exception:
            return None
        if big(acc):
            return None
    return acc


def match(fn, ns, ys):
    for n, y in zip(ns, ys):
        if fn(n) != y:
            return False
    return True


def run_B(ns, ys, all_ns, all_ys, t_end):
    tried = 0
    for R in terms(["n", "k", "r"], H, sample_nk(random.Random("P0-B")), t_end):
        if "'r'" not in repr(R) and R != "r":
            continue
        for e in (0, 1):
            tried += 1
            if match(lambda n: eval_B(R, e, n), ns, ys):
                if match(lambda n: eval_B(R, e, n), all_ns, all_ys):
                    return {"R": repr(R), "e": e, "ops": size(R)}, tried
        if time.process_time() > t_end:
            break
    return None, tried


def run_C(ns, ys, all_ns, all_ys, t_end):
    tried = 0
    for h in terms(["n", "k"], H - 1, sample_nk(random.Random("P0-C")), t_end):
        for op in loop2.BINARY:
            for e in (0, 1):
                tried += 1
                if match(lambda n: eval_C(h, op, e, n), ns, ys):
                    if match(lambda n: eval_C(h, op, e, n), all_ns, all_ys):
                        return {"h": repr(h), "op": op, "e": e, "ops": size(h) + 1}, tried
        if time.process_time() > t_end:
            break
    return None, tried


def run_A(tab, t_end):
    import l3f4_audit as AU
    off = min(tab); fit = {n: tab[n] for n in sorted(tab)[:16]}
    xs = [n for n in sorted(fit) if n - 3 in fit]
    leaves = {"x": tuple(xs), "r1": tuple(fit[n - 1] for n in xs), "r2": tuple(fit[n - 2] for n in xs), "r3": tuple(fit[n - 3] for n in xs)}
    AU.M_MAX = H
    members, done, _ = AU.search(leaves, tuple(fit[n] for n in xs), t_end)
    for t in members:
        memo = AU.predict(t, fit, max(tab))
        if all(memo.get(n) == y for n, y in tab.items()):
            return {"R": repr(t), "ops": size(t)}, done
    return None, done


def targets():
    rows = [json.loads(l) for l in open(os.path.join(HERE, "results/L3/ar56/audit_0of1.jsonl"))]
    data = {}
    for s, f in (("OEIS53", "results/L3/ar53/oeis_tasks.json"), ("OEIS54", "results/L3/ar54/oeis54_tasks.json")):
        for o in json.load(open(os.path.join(HERE, f)))["tasks"]:
            data[(s, o["id"])] = o
    out = []
    for r in rows:
        if r["class"] != "expressivity":
            continue
        o = data[(r["set"], r["id"])]
        tab = {o["offset"] + i: v for i, v in enumerate(o["terms"][:40])}
        out.append((r["id"], "seq", tab))
        ks = sorted(tab)
        d = {ks[i]: tab[ks[i]] - tab[ks[i - 1]] for i in range(1, len(ks))}
        if all(v >= 0 for v in d.values()) and len(d) >= 39:
            out.append((r["id"], "diff", d))
    return out


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (int(6.0 * 2 ** 30), int(6.0 * 2 ** 30)))
    loop3.set_dom("nat")
    inc = os.path.join(out, "p0.jsonl")
    done_keys = {(json.loads(l)["id"], json.loads(l)["kind"], json.loads(l)["rep"]) for l in open(inc)} if os.path.exists(inc) else set()
    for aid, kind, tab in targets():
        ks = sorted(tab)
        if min(ks) < 1:                                 # the fold ranges over k = 1..n: n must be >= 1 for every value
            tab = {n: v for n, v in tab.items() if n >= 1}; ks = sorted(tab)
        ns, ys = ks[:16], [tab[n] for n in ks[:16]]
        for rep in ("A", "B", "C"):
            if (aid, kind, rep) in done_keys:
                continue
            t0 = time.process_time(); end = t0 + CPU
            try:
                if rep == "A":
                    found, info = run_A(tab, end)
                elif rep == "B":
                    found, info = run_B(ns, ys, ks, [tab[n] for n in ks], end)
                else:
                    found, info = run_C(ns, ys, ks, [tab[n] for n in ks], end)
            except MemoryError:
                found, info = None, "memory"
            row = {"id": aid, "kind": kind, "rep": rep, "found": found, "info": info, "cpu": round(time.process_time() - t0, 2)}
            with open(inc, "a") as fh:
                fh.write(json.dumps(row) + "\n")
            print(aid, kind, rep, bool(found), row["cpu"], found, flush=True)
