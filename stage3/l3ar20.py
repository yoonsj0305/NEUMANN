"""AR20 (contract results/L3/L3_AR20_CONTRACT.md).
P1  symmetric set representation: for a semilattice g with finitely many join-irreducibles (JI), F(x) = g'-fold of F
    over {j in JI : j <= x} and the minimum below x (no element selection); orbit transfer under automorphisms
    (equivariant targets); evidence-driven group refinement; obstruction-stop; representation chooser across domains
P0  depth of prediction checks (DEEP2 / SHALLOW2 / RANDOM2)
Usage: python3 l3ar20.py P1 | P0"""
import json, os, random, sys, time, collections, itertools
import loop2, loop3
import l3s7_axiom as S7
import l3ar15_construct as C
import l3ar16 as A16
import l3ar17 as A17
import l3ar18 as A18
import l3ar19 as A19

OUT = "results/L3/ar20"
CPU = time.process_time


# ------------------------------------------------------------------ algebra from observation (domain-generic)
def semilattice(f, sample, n=300, seed="AR20-semi"):
    r = random.Random(seed)
    k = 0
    for _ in range(n * 3):
        a, b, c = r.choice(sample), r.choice(sample), r.choice(sample)
        ab = C.ap(f, a, b)
        if ab is None:
            continue
        k += 1
        if C.ap(f, a, a) != a or C.ap(f, b, a) != ab:
            return False
        bc = C.ap(f, b, c)
        if bc is not None and C.ap(f, ab, c) != C.ap(f, a, bc):
            return False
        if k >= n:
            break
    return k >= 50


def lattice(f, V):
    """order a <= b iff f(a,b) = b; join-irreducibles; minima; the elements below each x"""
    leq = lambda a, b: C.ap(f, a, b) == b
    below = {x: [a for a in V if a != x and leq(a, x)] for x in V}
    JI, mins = [], []
    for x in V:
        L = below[x]
        if not L:
            mins.append(x); continue
        j = L[0]
        for a in L[1:]:
            j = C.ap(f, j, a)
        if j != x:
            JI.append(x)
    return JI, mins, leq


def choose_representation(dom, V_finite, sample):
    """the same rule for every domain: ordered decomposition / set representation / obstruction / none"""
    loop3.set_dom(dom)
    out = {}
    for g, f in list(loop2.BINARY.items()):
        d = C.decompositions(dom, g, seed="AR20-decomp")
        if d is not None:
            out[g] = {"rep": "ordered", "dec": [repr(d["h"]), repr(d["t"])], "base": len(d["base"])}
            continue
        if semilattice(f, sample):
            if V_finite is None:
                out[g] = {"rep": "none (semilattice, no finite universe: join-irreducibles unbounded)"}
                continue
            JI, mins, _ = lattice(f, V_finite)
            out[g] = {"rep": "set" if len(JI) <= 64 else "none (JI > 64)", "JI": len(JI), "minima": len(mins)}
            continue
        out[g] = {"rep": "none"}
    return out


# ------------------------------------------------------------------ the set construction
class SetCons:
    def __init__(self, f, g2, V, JI, mins, leq):
        self.f, self.g2, self.leq = f, g2, leq
        self.JI, self.mins = JI, mins
        self.parts = {}

    def parts_of(self, x):
        if x not in self.parts:
            js = [j for j in self.JI if self.leq(j, x)]
            m = [b for b in self.mins if self.leq(b, x)]
            self.parts[x] = (js, m)
        return self.parts[x]

    def value(self, x, A):
        js, m = self.parts_of(x)
        vals = [A.get(v) for v in js + m]
        if not vals or any(v is None for v in vals):
            return None
        acc = vals[0]
        for v in vals[1:]:
            acc = C.ap(self.g2, acc, v)
            if acc is None:
                return None
        return acc


def orbits(points, sols, idx, V, group):
    """orbits of points under the automorphisms in group (list of index tuples)"""
    pi = {p: idx[p] for p in points}
    seen, orbs = set(), []
    for p in points:
        if p in seen:
            continue
        o = {V[s[pi[p]]] for s in group}
        o = {q for q in o if q in pi}
        seen |= o
        orbs.append((p, sorted(o, key=repr)))
    return orbs


def set_construct(task_f, fit, cons_list, V, idx, sols, policy, probes, deep, st):
    """cons_list: [(schema, SetCons)] (each with its own base). policy: NOSYM / SYM / EVID."""
    obs = dict(fit)

    def ask(x):
        if x not in obs:
            obs[x] = task_f(x); st["queries"] += 1
        return obs[x]

    def fill(base, group):
        A = {}
        if policy == "NOSYM":
            for b in base:
                A[b] = ask(b)
            return A
        for rep, orb in orbits(base, sols, idx, V, group):
            A[rep] = ask(rep)
            for q in orb:
                if q in obs:
                    A[q] = obs[q]; continue
                imgs = set()
                for s in group:
                    if V[s[idx[rep]]] == q:
                        fr = A[rep]
                        imgs.add(V[s[idx[fr]]] if fr in idx else None)
                if len(imgs) == 1 and None not in imgs:
                    A[q] = imgs.pop()
                else:
                    A[q] = ask(q)               # symmetry does not determine it: observe
        return A
    alive, refinements, groups = [], 0, []
    for sc, K in cons_list:
        base = sorted(set(K.JI) | set(K.mins), key=repr)
        group = list(sols)
        A = fill(base, group)
        if policy == "EVID":
            r = random.Random("AR20-evid/" + repr(sc) + repr(sorted(map(repr, fit))[:2]))
            while True:
                inferred = [q for q in base if q not in obs]
                bad = [q for q in r.sample(inferred, min(2, len(inferred))) if ask(q) != A[q]]
                if not bad:
                    break
                keep = []
                for s_ in group:            # keep the automorphisms consistent with every observed pair
                    ok = True
                    for x, y in obs.items():
                        if x in idx and y in idx:
                            sx = V[s_[idx[x]]]
                            if sx in obs and obs[sx] != V[s_[idx[y]]]:
                                ok = False; break
                    if ok:
                        keep.append(s_)
                group = keep if keep else [tuple(range(len(V)))]
                refinements += 1
                A = fill(base, group)
                if refinements > 8:
                    break
        groups.append(len(group))
        f = (lambda x, K=K, A=A: K.value(x, A))
        if all(f(x) == y for x, y in obs.items()):
            alive.append((f, sc))
    alive = [a for a in alive if all(a[0](x) == y for x, y in obs.items())]
    while len(alive) > 1:
        pv = [tuple(a[0](p) for p in probes) for a in alive]
        if len(set(pv)) == 1:
            break
        i = next(j for j in range(len(probes)) if len({v[j] for v in pv}) > 1)
        ask(probes[i])
        alive = [a for a in alive if a[0](probes[i]) == obs[probes[i]]]
    info = {"groups": groups, "refinements": refinements}
    if not alive:
        st["obs"] = list(obs.items()); return None, dict(info, why="no consistent set construction")
    f, sc = alive[0]
    if any(f(p) is None for p in probes):
        st["obs"] = list(obs.items()); return None, dict(info, why="incomplete")
    for x in deep:                                  # acceptance: predictions on the deepest inputs (P0 principle)
        if x not in obs and f(x) != ask(x):
            st["obs"] = list(obs.items()); return None, dict(info, why="deep prediction refuted")
    st["obs"] = list(obs.items())
    return f, dict(info, why="constructed", schema=list(sc), status=f"OBSERVED(deep predictions {len(deep)})")


# ------------------------------------------------------------------ rel tasks
def rel_tasks(V, sols, idx, JI, mins):
    loop3.set_dom("rel")
    r = random.Random("AR20-rel")
    U, B = loop2.UNARY, loop2.BINARY
    union = B["union"]
    by_n = collections.defaultdict(list)
    for v in V:
        by_n[v[0]].append(v)
    rng = random.Random("AR20-rel-samples")
    samp = [(rng.choice(by_n[n]), rng.choice(by_n[n])) for n in (2, 3) for _ in range(60)]
    is_hom = lambda f: all(f(C.ap(union, a, b)) == C.ap(union, f(a), f(b)) for a, b in samp)
    T = []
    seen = set()
    tries = 0
    while len([t for t in T if t["kind"] == "EQ-HOM"]) < 8 or len([t for t in T if t["kind"] == "NONHOM"]) < 8:
        tries += 1
        if tries > 5000:
            break
        import l3ar12_roles as R12
        term = R12.FAM.rand_term(r, ["x"], r.choice((1, 2, 3)), need="x")
        if term is None:
            continue
        f = (lambda t: (lambda x: C.safe(t, x)))(term)
        if any(f(v) is None for v in V[::7]):
            continue
        sig = tuple(f(v) for v in V[::11])
        if sig in seen:
            continue
        seen.add(sig)
        kind = "EQ-HOM" if is_hom(f) else "NONHOM"
        if len([t for t in T if t["kind"] == kind]) < 8:
            T.append({"kind": kind, "f": f, "desc": repr(term)})
    # FREE-HOM: an arbitrary image per atom (not equivariant, outside the language)
    for _ in range(8):
        img = {j: r.choice(by_n[j[0]]) for j in JI}
        T.append({"kind": "FREE-HOM", "f": _free(img, JI, mins, union), "desc": "free atom images"})
    # EQ-FREE: images chosen per atom orbit, Stab-invariant, transported by automorphisms (equivariant, outside the language)
    for _ in range(8):
        img = {}
        for rep, orb in orbits(JI, sols, idx, V, sols):
            stab = [s for s in sols if s[idx[rep]] == idx[rep]]
            n = rep[0]
            # a Stab-invariant image: union of random Stab-orbits of atoms of size n
            atoms_n = [j for j in JI if j[0] == n]
            sorb = orbits(atoms_n, sols, idx, V, stab)
            pick = [o for o in sorb if r.random() < 0.5] or [sorb[0]]
            im = (n, 0)
            for _, o in pick:
                for a in o:
                    im = C.ap(union, im, a)
            for s in sols:
                if s[idx[rep]] in [idx[q] for q in orb]:
                    img.setdefault(V[s[idx[rep]]], V[s[idx[im]]])
        T.append({"kind": "EQ-FREE", "f": _free(img, JI, mins, union), "desc": "equivariant atom images"})
    return T


def _free(img, JI, mins, union):
    def f(x):
        if x is None:
            return None
        acc = (x[0], 0)
        for j in JI:
            if j[0] == x[0] and C.ap(union, j, x) == x:
                acc = C.ap(union, acc, img[j])
        return acc
    return f


def run_P1():
    os.makedirs(OUT, exist_ok=True)
    S7.predictor = A17.predictor
    res = {"chooser": {}}
    # representation chooser on every domain (same code)
    loop3.set_dom("rel"); Vrel = list(loop2.DOM["universe"])
    loop3.set_dom("list"); Lsample = [tuple(t) for L in (1, 2, 3) for t in itertools.product(C.SYM, repeat=L)]
    t0 = CPU()
    res["chooser"]["list"] = choose_representation("list", None, Lsample)
    res["chooser"]["nat"] = choose_representation("nat", None, list(range(0, 300)))
    res["chooser"]["rel"] = choose_representation("rel", Vrel, Vrel)
    res["chooser_cpu"] = round(CPU() - t0, 2)
    print(json.dumps(res["chooser"], indent=0), flush=True)
    # rel experiment
    loop3.set_dom("rel")
    V = Vrel
    t0 = CPU()
    sols, idx, tb, acpu, capped = A19.automorphisms(V, dict(loop2.UNARY), dict(loop2.BINARY))
    res["automorphisms"] = {"n": len(sols), "cpu": round(CPU() - t0, 2), "capped": capped}
    B = loop2.BINARY
    lat = {g: lattice(B[g], V) for g in ("union", "inter")}
    # obstruction certificate cost (once): the AR19 computation on this universe
    t0 = CPU()
    ob = A19.obstruction(V, sols, idx, tb)
    cert_cpu = CPU() - t0
    res["obstruction"] = {g: (v["decomposable"], v["obstructed"]) for g, v in ob.items()}
    res["certificate_cpu"] = round(cert_cpu + res["automorphisms"]["cpu"], 2)
    # schemas observed on rel source laws (AR15 procedure); set-representable ones with a semilattice combiner
    raw = C.observe_schemas("rel", C.source_laws("rel"), "AR15-A-schema/rel")
    loop3.set_dom("rel")
    schemas = [sc for sc in raw if sc[0] in lat and semilattice(B[sc[1]], V) and sc[2] == 0]
    res["schemas"] = [list(s) for s in schemas]
    JIu, minsu, lequ = lat["union"]
    T = rel_tasks(V, sols, idx, JIu, minsu)
    res["tasks"] = collections.Counter(t["kind"] for t in T)
    rp = random.Random("AR20-probe")
    probes = [rp.choice(V) for _ in range(200)]
    deep = sorted(V, key=lambda v: -bin(v[1]).count("1"))
    deep = [v for v in deep if v[0] == 3][:2]
    hidden = [random.Random("AR20-hidden/%d" % i).choice(V) for i in range(40)]
    p = os.path.join(OUT, "P1_rows.jsonl")
    if os.path.exists(p):
        os.rename(p, p.replace(".jsonl", f"_interrupted{int(time.time())}.jsonl"))
    cons_all = []
    for sc in schemas:
        JI, mins, leq = lat[sc[0]]
        cons_all.append((sc, SetCons(B[sc[0]], B[sc[1]], V, JI, mins, leq)))
    for ti, Tk in enumerate(T):
        rf = random.Random(f"AR20-fit/{ti}")
        fit = [(x, Tk["f"](x)) for x in (rf.choice([v for v in V if v[0] >= 2]) for _ in range(3))]
        hy = [Tk["f"](x) for x in hidden]
        good = lambda F: F is not None and all(F(x) == y for x, y in zip(hidden, hy))
        rq = random.Random(f"AR20-randobs/{ti}")
        extra = [rq.choice(V) for _ in range(8)]
        for arm in ("BASELINE", "OBSTRUCT-STOP", "SET-NOSYM", "SET-SYM", "SET-EVID"):
            loop3.set_dom("rel")
            st = {"queries": 0}
            row = {"key": f"{ti}/{arm}", "task": ti, "kind": Tk["kind"], "arm": arm, "desc": Tk["desc"][:60]}
            t0 = CPU()
            F = None; info = {}
            if arm in ("BASELINE", "OBSTRUCT-STOP"):
                if arm == "BASELINE":
                    for g in list(B):
                        C.decompositions("rel", g, seed=f"AR20-base/{ti}")
                obs = fit + [(x, Tk["f"](x)) for x in extra]
                st["queries"] = len(extra)
                n = A16.first_l2(obs)
                row.update(correct=good(A16.l2_fn(n)), answered=n is not None, constructed=False, how="L2")
            else:
                F, info = set_construct(Tk["f"], fit, cons_all, V, idx, sols, arm.split("-")[1], probes, deep, st)
                if F is not None:
                    row.update(correct=good(F), answered=True, constructed=True, how="set", info=info)
                else:
                    n = A16.first_l2(st["obs"])
                    row.update(correct=good(A16.l2_fn(n)), answered=n is not None, constructed=False, how="L2", info=info)
            row.update(queries=st["queries"], cpu=round(CPU() - t0, 4))
            A16.put(p, row)
        print(ti, Tk["kind"], flush=True)
    json.dump(res, open(os.path.join(OUT, "P1_meta.json"), "w"), indent=1, default=str)


# ------------------------------------------------------------------ P0
def run_P0():
    S7.predictor = A17.predictor
    A18.derive2 = derive_depth
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "P0_rows.jsonl")
    if os.path.exists(p):
        os.rename(p, p.replace(".jsonl", f"_interrupted{int(time.time())}.jsonl"))
    probes = C.inputs("list", random.Random("AR18-P0-probe"), 200)
    sets = [("REPLAY", "AR18", [(g, A18.list_tasks(g)) for g in (1, 2, 3)]),
            ("INDEP", "AR19-indep", [(g, A19.indep_tasks(g)) for g in (1, 2, 3)])]
    orig = random.Random

    def indep2(gen):
        A19.random.Random = lambda s=None: orig(str(s).replace("AR19-indep", "AR20-indep") if s is not None else None)
        try:
            return A19.indep_tasks(gen)
        finally:
            A19.random.Random = orig
    sets.append(("INDEP2", "AR20-indep", [(g, indep2(g)) for g in (1, 2, 3)]))
    for tset, seedp, gens in sets:
        A18.SEEDP = seedp
        for pol in ("RANDOM2", "DEEP2", "SHALLOW2"):
            DEPTH[0] = pol
            A18.run_system("list", gens, f"{tset}-{pol}", "UNI", True, False, p, A19.put, A18.list_base_rules, probes)


DEPTH = ["RANDOM2"]


def derive_depth(dom, rules, fit, ask, probes, st):
    """AR19 derive3 with HOLDOUT2, the two checked inputs chosen by depth"""
    A19.POLICY[0] = "HOLDOUT2"
    pol = DEPTH[0]
    orig_sampler = A18.sampler

    def sampler(d, r):
        if pol == "DEEP2":
            return lambda: tuple(r.choice(C.SYM) for _ in range(9))
        if pol == "SHALLOW2":
            return lambda: tuple(r.choice(C.SYM) for _ in range(2))
        return orig_sampler(d, r)
    A18.sampler = sampler
    try:
        out = A19.derive3(dom, rules, fit, ask, probes, st)
    finally:
        A18.sampler = orig_sampler
    if A19.LAST.get("acc"):
        A19.LAST["acc"]["status"] = f"OBSERVED(predictions at {pol}, 2)"
    return out


if __name__ == "__main__":
    {"P1": run_P1, "P0": run_P0}[sys.argv[1]]()
