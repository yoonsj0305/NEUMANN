"""L3-SR4: autonomous axiomatization (contract results/L3/L3_SR4_AXIOM_CONTRACT.md, 8d35a5ca).
Given only observations of a relational phenomenon y = f(x), find laws (inclusions between substrate terms over x
and y), a minimal subset that determines f as its least (or greatest) model, and -- when no direct axiom set
determines f -- a definition y = D(x, z) through a concept z axiomatised on another family. The family name is used
only to fetch observations and to label output; no decision reads it.
Usage: python3 l3s4_axiom.py out_dir"""
import json, os, sys, time
import loop2, loop3, loop3_suite as S, l3_learn as L

FAMS = ["transitive_closure", "equivalence_closure", "mutual_reachability", "strong_component_equivalence",
        "common_descendant", "redundant_edges_removed"]
SEEDS = ["dev1", "dev2", "dev3", "dev4"]
MAXSIZE = 3


def terms(k=MAXSIZE):
    """all terms over leaves x, y with relational substrate ops, size <= k (size = number of ops)"""
    by = {0: ["x", "y"]}
    out = []
    for s in range(1, k + 1):
        cur = [(op, p) for op in loop2.UNARY for p in by[s - 1]]
        cur += [(op, p, q) for op in loop2.BINARY for s1 in range(s) for p in by[s1] for q in by[s - 1 - s1]]
        by[s] = cur
        out += [(t, s) for t in cur]
    return out


def ev(t, x, y):
    if t == "x":
        return x
    if t == "y":
        return y
    try:
        if len(t) == 2:
            a = ev(t[1], x, y)
            return None if a is None else loop2.UNARY[t[0]](a)
        a, b = ev(t[1], x, y), ev(t[2], x, y)
        return None if a is None or b is None else loop2.BINARY[t[0]](a, b)
    except Exception:
        return None


def polarity(t, pol=1):
    """set of polarities of y occurrences (comp flips; ident discards its argument)"""
    if t == "y":
        return {pol}
    if t == "x":
        return set()
    if t[0] == "ident":
        return set()
    if t[0] == "comp":
        return polarity(t[1], -pol)
    out = set()
    for c in t[1:]:
        out |= polarity(c, pol)
    return out


def sub(a, b):
    """a subset-of b for (n, mask) relations"""
    return a[0] == b[0] and a[1] & ~b[1] == 0


def full(n):
    return (n, (1 << (n * n)) - 1)


MODEL_MEMO = None    # AR3 b (B2): {(kind, laws, x, cap): model}; models are pure functions. None = off.


def _memo_model(kind, laws, x, cap, f):
    if MODEL_MEMO is None:
        return f(laws, x, cap)
    key = (kind, tuple(laws), x, cap)
    if key not in MODEL_MEMO:
        if len(MODEL_MEMO) > 400000:
            MODEL_MEMO.clear()                       # bounded memory; recomputation is exact
        MODEL_MEMO[key] = f(laws, x, cap)
    return MODEL_MEMO[key]


def least_model(lows, x, cap=200):
    return _memo_model("l", lows, x, cap, _least_model)


def greatest_model(ups, x, cap=200):
    return _memo_model("g", ups, x, cap, _greatest_model)


def _least_model(lows, x, cap=200):
    y = (x[0], 0)
    for _ in range(cap):
        m = y[1]
        for t in lows:
            v = ev(t, x, y)
            if v is None:
                return None
            m |= v[1]
        if m == y[1]:
            return y
        y = (x[0], m)
    return None


def _greatest_model(ups, x, cap=200):
    y = full(x[0])
    for _ in range(cap):
        m = y[1]
        for t in ups:
            v = ev(t, x, y)
            if v is None:
                return None
            m &= v[1]
        if m == y[1]:
            return y
        y = (x[0], m)
    return None


SHARE = False        # SR16: one value per (term, observation) inside discover / dedup (children looked up, exact)


def _shared_ev(obs):
    memo = {}

    def val(t, i):
        k = (t, i)
        if k in memo:
            return memo[k]
        if t == "x":
            v = obs[i][0]
        elif t == "y":
            v = obs[i][1]
        else:
            try:
                if len(t) == 2:
                    a = val(t[1], i)
                    v = None if a is None else loop2.UNARY[t[0]](a)
                else:
                    a, b = val(t[1], i), val(t[2], i)
                    v = None if a is None or b is None else loop2.BINARY[t[0]](a, b)
            except Exception:
                v = None
        memo[k] = v
        return v
    return val


LAWEV = None   # AR5 E-C: {(law, x, y): value} shared within a task (ev is pure); None = off


def discover(obs, T):
    """laws holding on every observation: lower 't <= y' and upper 'y <= t', monotone in y only"""
    lows, ups, n_eval = [], [], 0
    obs = list(obs)
    val = _shared_ev(obs) if SHARE else None
    if LAWEV is not None:
        base = val
        memo = LAWEV
        if len(memo) > 600000:
            memo.clear()

        def val(t, i, base=base):
            x, y = obs[i]
            key = (t, x, y)
            v = memo.get(key, memo)
            if v is memo:
                v = base(t, i) if base else ev(t, x, y)
                memo[key] = v
            return v
    for t, s in T:
        pol = polarity(t)
        if -1 in pol:
            continue
        lo = up = True
        for i, (x, y) in enumerate(obs):
            n_eval += 1
            v = val(t, i) if val else ev(t, x, y)
            if v is None:
                lo = up = False
                break
            if lo and not sub(v, y):
                lo = False
            if up and not sub(y, v):
                up = False
            if not lo and not up:
                break
        if lo and t != "y":
            lows.append((t, s))
        if up and t != "y":
            ups.append((t, s))
    # laws with the same value vector on every observation are interchangeable for determination on the
    # observations; keeping only the smallest is exactly what largest-first greedy removal would leave
    def dedup(laws):
        seen, out = set(), []
        for t, s in sorted(laws, key=lambda z: (z[1], repr(z[0]))):
            vec = tuple(val(t, i) for i in range(len(obs))) if val else tuple(ev(t, x, y) for x, y in obs)
            if vec in seen:
                continue
            seen.add(vec); out.append((t, s))
        return out
    return dedup(lows), dedup(ups), n_eval


def determines(kind, laws, obs):
    f = least_model if kind == "lfp" else greatest_model
    for x, y in obs:
        if f([t for t, _ in laws], x) != y:
            return False
    return True


def minimize(kind, laws, obs):
    """drop laws (largest first) while the set still determines the observations"""
    keep = sorted(laws, key=lambda z: (z[1], repr(z[0])))
    for law in sorted(laws, key=lambda z: (-z[1], repr(z[0]))):
        trial = [l for l in keep if l != law]
        if determines(kind, trial, obs):
            keep = trial
    necessary = all(not determines(kind, [l for l in keep if l != law], obs) for law in keep)
    return keep, necessary


def axiomatize(obs, T):
    lows, ups, n_eval = discover(obs, T)
    for kind, laws in (("lfp", lows), ("gfp", ups)):
        if laws and determines(kind, laws, obs):
            ax, nec = minimize(kind, laws, obs)
            return {"kind": kind, "axioms": [repr(t) for t, _ in ax], "necessary": nec,
                    "n_lower": len(lows), "n_upper": len(ups), "n_eval": n_eval}
    return {"kind": None, "n_lower": len(lows), "n_upper": len(ups), "n_eval": n_eval}


def model_fn(system):
    import ast
    laws = [ast.literal_eval(a) if a not in ("x", "y") else a for a in system["axioms"]]
    f = least_model if system["kind"] == "lfp" else greatest_model
    return lambda x: f(laws, x)


def define(obs, concepts, k=MAXSIZE):
    """y = D(x, z): smallest definition over leaves x and a concept z = model of another family's axiom system"""
    for cname, zf in concepts:
        zs = [zf(x) for x, _ in obs]
        if any(z is None for z in zs):
            continue
        for t, s in terms(k):
            ok = True
            for (x, y), z in zip(obs, zs):
                if ev(t, x, z) != y:            # leaf "y" plays the role of the concept z here
                    ok = False
                    break
            if ok:
                return {"concept": cname, "definition": repr(t), "size": s}
    return None


def observations(fam, seed, with_af, q):
    ref = S.FAMILIES["rel"][fam]
    task = S.make_task(loop2.DOM, ref, f"{seed}:{fam}")
    obs = [(x, y) for p in ("train", "test", "valid") for x, y in task[p]]
    if with_af:
        for x in L.af_inputs("rel"):
            q["n"] += 1
            obs.append((x, ref(x)))
    return obs


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    loop3.set_dom("rel")
    T = terms()
    res = {}
    for seed in SEEDS:
        for fam in FAMS:
            r = {}
            for phase, af in (("A1", False), ("A2", True)):
                q = {"n": 0}
                t0 = time.process_time()
                obs = observations(fam, seed, af, q)
                ax = axiomatize(obs, T)
                ax["cpu"] = round(time.process_time() - t0, 3)
                ax["queries"] = q["n"]; ax["n_obs"] = len(obs)
                r[phase] = ax
            res[(fam, seed)] = r
            print(seed, fam.ljust(30), {p: (v["kind"], v.get("axioms")) for p, v in r.items()}, flush=True)
    # concept formation: families without a direct axiom system use other families' systems (same seed)
    for seed in SEEDS:
        for fam in FAMS:
            r = res[(fam, seed)]
            for phase in ("A1", "A2"):
                if r[phase]["kind"] is not None:
                    continue
                concepts = [(f2, model_fn(res[(f2, seed)][phase])) for f2 in FAMS
                            if f2 != fam and res[(f2, seed)][phase]["kind"] is not None]
                q = {"n": 0}
                t0 = time.process_time()
                obs = observations(fam, seed, phase == "A2", q)
                d = define(obs, concepts)
                r[phase]["concept_definition"] = d
                r[phase]["concept_cpu"] = round(time.process_time() - t0, 3)
            print(seed, fam.ljust(30), "concept", {p: r[p].get("concept_definition") for p in ("A1", "A2")}, flush=True)
    json.dump({f"{k[0]}|{k[1]}": v for k, v in res.items()}, open(f"{out}/axioms.json", "w"), indent=1)
