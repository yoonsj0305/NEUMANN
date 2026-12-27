"""AR19 (contract results/L3/L3_AR19_CONTRACT.md).
P0  evidence-based adoption: premise-instance tests of a construction's schema before adoption (PREMISE2) vs UNIQUE /
    HOLDOUT2 / ALLHOLD on the AR18 replay and on independent tasks with OUT targets
P1  automorphism obstruction: decomposability of a domain under its operation language (list, nat, rel)
P2  observation selector absorption: QBC-distinct / QBC-entropy / STRUCT2 / RANDOM
Usage: python3 l3ar19.py P0 | P1 | P2"""
import json, math, os, random, sys, time, collections
import loop2, loop3
import l3s7_axiom as S7
import l3ar15_construct as C
import l3ar16 as A16
import l3ar17 as A17
import l3ar18 as A18

OUT = "results/L3/ar19"
CPU = time.process_time
SYM = C.SYM
POLICY = ["UNIQUE"]
LAST = {}


# ------------------------------------------------------------------ P0: adoption with evidence
def derive3(dom, rules, fit, ask, probes, st):
    loop3.set_dom(dom)
    obs = dict(fit)
    cands = []
    for e, sp in rules:
        dec = A17.rule_dec(sp)
        K = C.Construction(dom, (sp["g"], sp["g"], sp["pi"]), dec)
        base = set(dec["base"]); ok = True
        for x in [x for x, _ in fit] + list(probes):
            bs = K.base_of(x)
            if bs is None:
                ok = False; break
            base |= bs
        if ok and len(base) <= 16:
            cands.append((e, sp, K, sorted(base, key=repr), A17.comb_fn(sp)))
    for b in sorted({b for c in cands for b in c[3]}, key=repr):
        if b not in obs:
            obs[b] = ask(b); st["queries"] += 1
    alive = []
    for e, sp, K, base, c in cands:
        A = {b: obs[b] for b in base}
        if any(v is None for v in A.values()):
            continue
        if any(C.ap(c, *((A[b1], A[b2]) if sp["pi"] == 0 else (A[b2], A[b1]))) != A[b3] for b1, b2, b3 in C.closure_constraints(K, base)):
            continue
        f = (lambda x, K=K, A=A, c=c: K.value(x, A, c))
        if all(f(x) == y for x, y in obs.items()):
            alive.append((f, e, sp, A, c))
    while len(alive) > 1:
        pv = [tuple(a[0](p) for p in probes) for a in alive]
        if len(set(pv)) == 1:
            break
        i = next(j for j in range(len(probes)) if len({v[j] for v in pv}) > 1)
        obs[probes[i]] = ask(probes[i]); st["queries"] += 1
        alive = [a for a in alive if a[0](probes[i]) == obs[probes[i]]]
    pol = POLICY[0]
    acc = None
    if pol == "ALLHOLD":
        alive = []
    r = random.Random(f"AR19-accept/{dom}/{len(obs)}/{sorted(map(repr, obs))[:3]}")
    while alive:
        f, e, sp, A, c = alive[0]
        if not A16.complete_on(f, probes):
            alive.pop(0); continue
        if pol == "UNIQUE":
            acc = {"status": "HYPOTHESIS (unique consistent)", "premise_free": 0, "premise_new": 0, "holdout": 0}
            break
        if pol == "HOLDOUT2":
            s = A18.sampler(dom, r) if dom != "nat" else (lambda: r.randrange(0, 301))
            xs = []
            while len(xs) < 2:
                x = s()
                if x not in obs and x not in xs:
                    xs.append(x)
            bad = None
            for x in xs:
                obs[x] = ask(x); st["queries"] += 1
                if f(x) != obs[x]:
                    bad = x; break
            if bad is None:
                acc = {"status": "OBSERVED(holdout 2)", "premise_free": 0, "premise_new": 0, "holdout": 2}
                break
            alive = [a for a in alive if a[0](bad) == obs[bad]]
            continue
        # PREMISE2: the target's own schema instances F(g(a,b)) = c(pi(F a, F b)) with observed F a, F b
        g = loop2.BINARY[sp["g"]]
        rhs = lambda a, b: C.ap(c, *((obs[a], obs[b]) if sp["pi"] == 0 else (obs[b], obs[a])))
        keys = list(obs)
        bad, free = None, 0
        for a in keys:
            for b in keys:
                z = C.ap(g, a, b)
                if z is not None and z in obs and z != a and z != b:
                    free += 1
                    if obs[z] != rhs(a, b):
                        bad = z; break
            if bad is not None:
                break
        new = 0
        if bad is None:
            pairs = [(a, b) for a in keys for b in keys if a != b]
            r.shuffle(pairs)
            for a, b in pairs:
                if new >= 2:
                    break
                z = C.ap(g, a, b)
                if z is None or z in obs or (dom == "list" and len(z) > 12) or (dom == "nat" and z > 600):
                    continue
                obs[z] = ask(z); st["queries"] += 1; new += 1
                if obs[z] != rhs(a, b):
                    bad = z; break
        if bad is None:
            acc = {"status": f"OBSERVED(premise {free}+{new})", "premise_free": free, "premise_new": new, "holdout": 0}
            break
        alive = [a for a in alive if a[0](bad) == obs[bad]]
        alive = [a for a in alive if a[1] is not e]
    st["obs"] = list(obs.items())
    if not alive or acc is None:
        LAST.pop("acc", None)
        return None, None, None
    LAST["acc"] = acc
    f, e, sp, A, c = alive[0]
    return f, (e, sp), A


def put(p, row):
    if row.get("constructed"):
        row["accept"] = LAST.get("acc")
    LAST.pop("acc", None)
    A16.put(p, row)


def indep_tasks(gen):
    loop3.set_dom("list")
    r = random.Random(f"AR19-indep/{gen}")
    T = []
    hom = lambda anti: A17.hom_task(r, anti)
    if gen == 1:
        for anti in (False, False, True, True):
            f, d = hom(anti); T.append({"kind": d[0], "f": f, "desc": repr(d[1]), "nfit": 3})
        for t in [("sort", "x"), ("dedup", "x"), ("head", "x"), ("last", "x"), ("rev", "x"), ("evens", "x"), ("rotl", "x")]:
            T.append({"kind": "LAW", "f": (lambda t: (lambda x: C.safe(t, x)))(t), "desc": repr(t), "nfit": 16})
        return T
    comp = ([("sort",), ("dedup",), ("head", "sort"), ("last", "sort"), ("head",), ("last",)] if gen == 2 else
            [("last", "sort"), ("dedup", "sort"), ("head", "dedup"), ("sort",), ("last",), ("head", "sort")])
    out = [("evens",), ("rotl",), ("tail",), ("init",)]
    for kind, posts in (("COMP", comp), ("OUT", out)):
        for post in posts:
            f0, d = hom(r.random() < 0.5)
            T.append({"kind": kind, "f": (lambda f0, post: (lambda x: A17._post(post, f0(x))))(f0, post),
                      "desc": f"{'.'.join(post)} . {d[0]} {d[1]}", "nfit": 3})
    for anti in (False, True):
        f, d = hom(anti); T.append({"kind": d[0], "f": f, "desc": repr(d[1]), "nfit": 3})
    for t in [t for t in C.tasks_for("list", random.Random(f"AR19-indep-non/{gen}")) if t["kind"] == "LIST-NON"][:2]:
        T.append({"kind": "NON", "f": t["f"], "desc": t["desc"], "nfit": 3})
    return T


def run_P0():
    S7.predictor = A17.predictor
    A18.derive2 = derive3
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "P0_rows.jsonl")
    if os.path.exists(p):
        os.rename(p, p.replace(".jsonl", f"_interrupted{int(time.time())}.jsonl"))
    probes = C.inputs("list", random.Random("AR18-P0-probe"), 200)
    for tset, seedp, gens in (("REPLAY", "AR18", [(g, A18.list_tasks(g)) for g in (1, 2, 3)]),
                              ("INDEP", "AR19-indep", [(g, indep_tasks(g)) for g in (1, 2, 3)])):
        A18.SEEDP = seedp
        for pol in ("UNIQUE", "PREMISE2", "HOLDOUT2", "ALLHOLD"):
            POLICY[0] = pol
            A18.run_system("list", gens, f"{tset}-{pol}", "UNI", True, False, p, put, A18.list_base_rules, probes)


# ------------------------------------------------------------------ P1: automorphisms of an operation language
def tables(V, U, B):
    idx = {v: i for i, v in enumerate(V)}
    tu = {u: [idx.get(C.ap(f, v), -1) for v in V] for u, f in U.items()}
    tb = {b: [[idx.get(C.ap(f, v, w), -1) for w in V] for v in V] for b, f in B.items()}
    return idx, tu, tb


def colours(n, tu, tb, rounds=4):
    col = [0] * n
    for _ in range(rounds):
        new = []
        for i in range(n):
            sig = [col[i]]
            for u, t in tu.items():
                j = t[i]; sig.append((-1 if j < 0 else col[j], j == i))
            for b, t in tb.items():
                row = collections.Counter((col[j], -1 if t[i][j] < 0 else col[t[i][j]]) for j in range(n))
                colm = collections.Counter((col[j], -1 if t[j][i] < 0 else col[t[j][i]]) for j in range(n))
                sig.append((t[i][i] == i, tuple(sorted(row.items())), tuple(sorted(colm.items()))))
            new.append(repr(sig))
        m = {s: k for k, s in enumerate(sorted(set(new)))}
        col2 = [m[s] for s in new]
        if len(set(col2)) == len(set(col)):
            col = col2; break
        col = col2
    return col


def automorphisms(V, U, B, limit=2000, tmax=300.0):
    t0 = CPU()
    n = len(V)
    idx, tu, tb = tables(V, U, B)
    col = colours(n, tu, tb)
    sols = []

    def propagate(phi, inv, i, j, stack):
        stack.append((i, j))
        while stack:
            a, b = stack.pop()
            if phi[a] != -1:
                if phi[a] != b:
                    return False
                continue
            if inv[b] != -1 or col[a] != col[b]:
                return False
            phi[a] = b; inv[b] = a
            for u, t in tu.items():
                x, y = t[a], t[b]
                if (x < 0) != (y < 0):
                    return False
                if x >= 0:
                    stack.append((x, y))
            for bb, t in tb.items():
                for k in range(n):
                    pk = phi[k]
                    if pk == -1:
                        continue
                    for (x, y) in ((t[a][k], t[b][pk]), (t[k][a], t[pk][b])):
                        if (x < 0) != (y < 0):
                            return False
                        if x >= 0:
                            stack.append((x, y))
        return True

    def rec(phi, inv):
        if len(sols) >= limit or CPU() - t0 > tmax:
            return
        free = [i for i in range(n) if phi[i] == -1]
        if not free:
            sols.append(tuple(phi)); return
        i = min(free, key=lambda i: sum(1 for j in range(n) if inv[j] == -1 and col[j] == col[i]))
        for j in range(n):
            if inv[j] == -1 and col[j] == col[i]:
                p2, i2 = list(phi), list(inv)
                if propagate(p2, i2, i, j, []):
                    rec(p2, i2)

    rec([-1] * n, [-1] * n)
    return sols, idx, tb, CPU() - t0, CPU() - t0 > tmax


def obstruction(V, sols, idx, tb):
    """per binary g: points decomposable as g(a,b) with a,b != x, but not with a,b fixed by Stab(x)"""
    n = len(V)
    out = {}
    for g, t in tb.items():
        obs_pts, decomposable = [], 0
        for x in range(n):
            pairs = [(a, b) for a in range(n) for b in range(n) if t[a][b] == x and a != x and b != x]
            if not pairs:
                continue
            decomposable += 1
            stab = [s for s in sols if s[x] == x]
            fix = {v for v in range(n) if all(s[v] == v for s in stab)}
            if not any(a in fix and b in fix for a, b in pairs):
                obs_pts.append(repr(V[x]))
        out[g] = {"decomposable": decomposable, "obstructed": len(obs_pts), "examples": obs_pts[:6]}
    return out


def run_P1():
    os.makedirs(OUT, exist_ok=True)
    res = {}
    cases = []
    loop3.set_dom("list")
    Vl = [tuple(t) for L in (1, 2, 3) for t in __import__("itertools").product(SYM, repeat=L)]
    cases.append(("list", Vl))
    cases.append(("nat", list(range(0, 41))))
    loop3.set_dom("rel")
    U = loop2.DOM["universe"]
    cases.append(("rel-n2", [v for v in U if v[0] == 2]))
    cases.append(("rel-n3", [v for v in U if v[0] == 3]))
    search = {"list": {"cat": True, "il": True}, "nat": {"add": True}, "rel-n2": {}, "rel-n3": {}}
    for name, V in cases:
        dom = name.split("-")[0]
        loop3.set_dom(dom)
        sols, idx, tb, cpu, capped = automorphisms(V, dict(loop2.UNARY), dict(loop2.BINARY))
        ob = obstruction(V, sols, idx, tb)
        found = search[name]
        sound = all(not found.get(g, False) for g, v in ob.items() if v["obstructed"] > 0)
        res[name] = {"V": len(V), "automorphisms": len(sols), "capped": capped, "cpu": round(cpu, 2), "per_op": ob,
                     "decomposition_found_by_search": found, "sound": sound}
        print(name, len(V), "aut", len(sols), "capped", capped, round(cpu, 1), {g: (v["decomposable"], v["obstructed"]) for g, v in ob.items()}, "sound", sound, flush=True)
    json.dump(res, open(os.path.join(OUT, "P1.json"), "w"), indent=1)


# ------------------------------------------------------------------ P2
def select_entropy(obs, rules, dec, Q, probes, rc):
    cat = loop2.BINARY["cat"]
    cs = A17.candidates(obs, rules, dec, probes)
    if not cs:
        return None
    seen = {x for x, _ in obs}
    committee = []
    for j in range(8):
        sp, K, A, base = cs[j % len(cs)]
        B = dict(A)
        for b in base:
            if b not in B:
                B[b] = tuple(rc.choice(SYM) for _ in range(rc.randrange(1, 4)))
        committee.append(lambda x, K=K, B=B: K.value(x, B, cat))
    best, bx = 0.0, None
    for x in Q:
        if x in seen:
            continue
        cnt = collections.Counter(g(x) for g in committee)
        h = -sum(c / 8 * math.log2(c / 8) for c in cnt.values())
        if h > best + 1e-12:
            best, bx = h, x
    return bx


def run_P2():
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "P2_rows.jsonl")
    if os.path.exists(p):
        os.rename(p, p.replace(".jsonl", f"_interrupted{int(time.time())}.jsonl"))
    loop3.set_dom("list")
    dec = C.decompositions("list", "cat")
    rules = [({"pi": pi}, C.Construction("list", ("cat", "cat", pi), dec), None) for pi in (0, 1)]
    r0 = random.Random("AR19-P2-pool")
    pool = [A17.skew_list(r0) for _ in range(200)]
    Q = list(dict.fromkeys(pool + [(a,) for a in SYM] + [(a, b) for a in SYM for b in SYM]))
    probes = [A17.skew_list(random.Random("AR19-P2-probe/%d" % i)) for i in range(200)]
    hidden = [A17.skew_list(random.Random("AR19-P2-hidden/%d" % i)) for i in range(200)]
    rt = random.Random("AR19-P2-tasks")
    T = []
    for anti in (False, True):
        for _ in range(32):
            f, d = A17.hom_task(rt, anti); T.append((d[0], f))
    BUD = (0, 1, 2, 3, 4, 6)
    for ti, (kind, f) in enumerate(T):
        for pol in ("QBC-distinct", "QBC-entropy", "STRUCT2", "RANDOM"):
            ri = random.Random(f"AR19-P2-init/{ti}")
            obs = [(x, f(x)) for x in ri.sample(pool, 3)]
            rq = random.Random(f"AR19-P2-rand/{ti}"); rc = random.Random(f"AR19-P2-qbc/{ti}")
            row = {"key": f"{ti}/{pol}", "task": ti, "kind": kind, "policy": pol, "by_budget": {}}
            sel = 0.0
            for k in range(0, max(BUD) + 1):
                if k in BUD:
                    row["by_budget"][k] = A17.judge(obs, rules, dec, probes, hidden, f)
                if k == max(BUD):
                    break
                t0 = CPU()
                if pol == "QBC-distinct":
                    x = A17.select("QBC", obs, rules, dec, Q, probes, rq, rc)
                elif pol == "QBC-entropy":
                    x = select_entropy(obs, rules, dec, Q, probes, rc)
                elif pol == "STRUCT2":
                    x = A18.select_struct2(obs, rules, dec, Q, probes)
                else:
                    x = A17.select("RANDOM", obs, rules, dec, Q, probes, rq, rc)
                sel += CPU() - t0
                if x is None:
                    x = rq.choice(Q)
                obs.append((x, f(x)))
            row["select_cpu"] = round(sel, 4)
            A16.put(p, row)
        print(ti, kind, flush=True)


if __name__ == "__main__":
    {"P0": run_P0, "P1": run_P1, "P2": run_P2}[sys.argv[1]]()
