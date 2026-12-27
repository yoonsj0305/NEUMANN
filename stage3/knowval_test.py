"""Causal value of acquired knowledge -- engine side (results/L3/KNOWVAL_CONTRACT.md; nsub unchanged, enumeration by l3pc_fast).
At every task of a stream (state = the stream's own knowledge) the task is solved again with
  NONE            no knowledge
  one item        each active item alone: OWN, its three SHADOWS, one item of ANOTHER stream           (diagnosis: choice is assumed)
  all items       the engine as it is, with OWN / SHADOW k / OTHER lists of the same length and order   (engine)
SHADOW of an item: the same structure kinds, number of unary and binary operations, leaf set and dependencies (themselves
shadows), so the same size, language and evaluation cost; operations, tree shape and initial values are random; accepted if
defined wherever the item is, not equal to it, and description length on the item's own indices within DLTOL of the item's.
Costs: every run keeps a ledger (solve_with); bookkeeping() measures forming/registering/keeping. Reads fit terms and judged indices only.  python3 knowval_test.py <stream> <cfg> <factor> <singles 0|1> <outdir>"""
import contextlib, hashlib, io, json, os, random, sys, time
import l3pc_fast; l3pc_fast.install()
import l3pc_sep_test as T
from nsub import run as R
from nsub.apply import Fn, ev
from nsub.sem import _U, _B, BOUND
from nsub.solve import ops
HERE = os.path.dirname(os.path.abspath(__file__))
UN, BN = list(_U), list(_B)
DLTOL, TRIES, NSH, SEED = 0.25, 3000, 3, "KNOWVAL-1"
OTHER = {"REL": "UNREL59", "REV": "UNREL59", "UNREL": "HID59", "REL59": "UNREL", "HID59": "UNREL", "UNREL59": "REL"}
OTHER.update({f"LINK{g}": f"LINK{g % 5 + 1}" for g in range(1, 6)}); OTHER.update({f"NAT{g}": f"NAT{g % 5 + 1}" for g in range(1, 6)})
GCPU = [0.0]
GEN = {"tries": 0, "apps": 0, "made": 0, "failed": 0}
Q = T.context("C2c", 1)                                    # evaluation context of the controls (its counter is not the engine's)


def solve_with(o, items, cfg, f, mode="wu"):
    """l3pc_sep_test.attempt with a cost ledger: a total work, k work opened by knowledge, e evaluation of knowledge for the search,
    v evaluation of the answer at the judged indices. Leaves no trace in the knowledge."""
    ctx = T.context(cfg, f) if mode == "wu" else T.Context(T.Config(**dict(R.CONFIGS[cfg], cpu=20.0 * f)), "cpu", T.K)
    lib = dict(items); assert len(lib) == len(items); tab = T.table(o)
    with T.borrowed(lib.values(), ctx):
        c0 = time.process_time(); s, pred, unk, formed = None, None, None, []
        try:
            s = T.solve(tab, lib, list(lib), 0, "ML", ctx.now() + ctx.cfg.cpu, formed, ctx, None, [])
            a, cpu = ctx.apps[0], time.process_time() - c0
            if s is not None:
                fn = R.build_fn(tab, s, lib, ctx); pred = [fn(n) for n in o["judged_idx"]]
        except MemoryError:
            s, pred, a, cpu, unk = None, None, ctx.apps[0], time.process_time() - c0, "memory"
        own = ctx.stats.get("owner", {}); ctx.end_task()
        r = {"s": T.show(s) if s else None, "p": pred, "a": a, "k": sum(v for c, v in own.items() if c is not None), "e": ctx.stats.get("supply", {}).get("knowledge", [0, 0])[1],
             "v": ctx.apps[0] - a, "u": sorted(T.uses(s)) if s else []}
    if unk: r["unk"] = unk
    if mode != "wu": r["cpu"] = cpu
    return r


def identity(o, g):
    """does an item reproduce the fit window by the defining identity of 'related' alone (no search)?  0: y = K(n);
    1: y = y(n-1) + K(n); 2: y = 2y(n-1) - y(n-2) + K(n).  None if none of them does. Uses fit terms only."""
    t = T.table(o); ns = sorted(t)
    with T.borrowed([g], Q):
        K = {n: g(n) for n in ns}
    for j, r in enumerate((lambda n: t[n], lambda n: t[n] - t[n - 1], lambda n: t[n] - 2 * t[n - 1] + t[n - 2])):
        if all(K[n] is not None and r(n) == K[n] for n in ns[3:]):
            return j
    return None


BOOK = {"solve_cpu": 0.0, "build_calls": 0, "build_cpu": 0.0}
_solve0, _build0 = R.solve, R.build_fn


def _timed_solve(*a, **k):
    c = time.process_time()
    try:
        return _solve0(*a, **k)
    finally:
        BOOK["solve_cpu"] += time.process_time() - c


def _timed_build(*a, **k):
    c = time.process_time()
    try:
        return _build0(*a, **k)
    finally:
        BOOK["build_calls"] += 1; BOOK["build_cpu"] += time.process_time() - c


def bookkeeping(stream, cfg, f, arm):
    """CPU of everything a stream run does besides solving: forming, registering and keeping knowledge, choosing the active list"""
    R.solve, R.build_fn = _timed_solve, _timed_build
    try:
        BOOK.update(solve_cpu=0.0, build_calls=0, build_cpu=0.0); ctx, aud = T.context(cfg, f), {}; c = time.process_time()
        with contextlib.redirect_stdout(io.StringIO()):
            out = R.run_stream(view(stream), arm, ctx, aud)
        tot = time.process_time() - c; lib = aud["lib"]
        return {"other_cpu": tot - BOOK["solve_cpu"], "build_calls": BOOK["build_calls"], "build_cpu": BOOK["build_cpu"], "work": sum(t["apps"] for t in out),
                "items": len(lib), "entries": sum(len(g.obs) for g in lib.values()), "bytes": sum(len(json.dumps([sorted(g.obs.items()), repr(g.struct[:3])])) for g in lib.values())}
    finally:
        R.solve, R.build_fn = _solve0, _build0


def view(s):
    f = "results/L3/sep/sep_fit.json" if s.startswith(("LINK", "NAT")) else "results/L3/phaseC/sep/dev_fit.json"
    return json.load(open(os.path.join(HERE, f)))[s]


def leaves(t):
    return [t] if isinstance(t, str) else [x for c in t[1:] for x in leaves(c)]


def nbin(t):
    return 0 if isinstance(t, str) else (len(t) == 3) + sum(nbin(c) for c in t[1:])


def tree(rng, u, b, L):
    if u + b == 0:
        return rng.choice(L)
    if rng.random() < u / (u + b):
        return (rng.choice(UN), tree(rng, u - 1, b, L))
    b1 = rng.randint(0, b - 1); u1 = rng.randint(0, u)
    return (rng.choice(BN), tree(rng, u1, b1, L), tree(rng, u - u1, b - 1 - b1, L))


def dl(vals):
    return Q.sem.dl(vals)


def draw(f, rng, shadow_of):
    """one random structure with the shape of f, evaluated on the indices of f.obs; None if undefined"""
    ks = sorted(f.obs); s = f.struct
    cid = s[2]
    deps = {} if cid is None else {cid: shadow_of(cid, f.deps[cid])}
    if any(d is None for d in deps.values()):
        return None
    m = max(3, *[f.obs[k] for k in ks[:3]])
    if s[0] == "T":
        L = sorted(set(leaves(s[1]))); n = ops(s[1]); b = nbin(s[1])
        if n == 0:
            t = rng.choice(["r1", "r2", "r3"]) if L[0][0] == "r" else L[0]
        else:
            t = tree(rng, n - b, b, L)
            if set(leaves(t)) != set(L):
                return None
        selfref = any(x[0] == "r" for x in leaves(t)); st = ("T", t, cid)
        base = {k: rng.randint(0, m) for k in ks[:3]} if selfref else {}
        g = Fn(base or {ks[0]: 0}, st, deps, Q)
        if not selfref:
            v = {}
            for k in ks:
                env = {"x": k, "r1": None, "r2": None, "r3": None}
                if cid is not None:
                    env["z"] = deps[cid](k)
                    if env["z"] is None:
                        return None
                v[k] = ev(t, env, Q)
        else:
            v = {k: g(k) for k in ks}
    else:
        sub = draw(s[3], rng, shadow_of)
        if sub is None:
            return None
        st = ("R", s[1], cid, sub); v = {}
        for i, k in enumerate(ks):
            if s[1] == "r1":
                if i == 0:
                    v[k] = rng.randint(0, m); continue
                q = v[k - 1]
            else:
                q = deps[cid](k)
            z = sub(k)
            if q is None or z is None or q + z > BOUND:
                return None
            v[k] = q + z
    if any(x is None or x < 0 or x > BOUND for x in v.values()):
        return None
    return Fn(v, st, deps, Q)


def shadow(name, f, k, cache):
    """k-th shadow of item name (made once, reused at every task)"""
    key = (name, k)
    if key in cache:
        return cache[key]
    cache[key] = None
    rng = random.Random(f"{SEED}|{name}|{k}"); ks = sorted(f.obs); own = [f.obs[i] for i in ks]
    d0, need = dl(own), min(3, len(set(own))); a0 = Q.apps[0]
    ahead = [i for i in range(ks[-1] + 1, ks[-1] + 31) if f(i) is not None]
    for _ in range(TRIES):
        GEN["tries"] += 1
        g = draw(f, rng, lambda c, h: shadow(c, h, k, cache))
        if g is None:
            continue
        w = [g.obs[i] for i in ks]
        if w == own or len(set(w)) < need or abs(dl(w) - d0) > DLTOL * d0 or any(g(i) is None for i in ahead):
            continue
        if any(w == [h.obs[i] for i in ks] for (n2, k2), h in cache.items() if n2 == name and h is not None):
            continue
        cache[key] = g; break
    GEN["apps"] += Q.apps[0] - a0; GEN["made" if cache[key] is not None else "failed"] += 1
    return cache[key]


def feat(f):
    def sz(s):
        return ops(s[1]) + (s[2] is not None) if s[0] == "T" else 1 + (s[2] is not None) + sz(s[3].struct)
    def ref(s):
        return any(x[0] == "r" for x in leaves(s[1])) if s[0] == "T" else (s[1] == "r1" or ref(s[3].struct))
    return sz(f.struct), ref(f.struct), dl(list(f.obs.values())), min(f.obs)


def matched_other(f, pool, used):
    """nearest item (a repeated use costs 0.5) of the other stream: same self-reference class, starts no later, then size, then description length"""
    z, r, d, lo = feat(f)
    c = [(abs(z - fz) + abs(d - fd) / max(d, 1) + 0.5 * used.get(n, 0), n) for n, (g, (fz, fr, fd, flo)) in pool.items() if fr == r and flo <= lo]
    if not c:
        return None
    n = min(c)[1]; used[n] = used.get(n, 0) + 1
    return n


def main(stream, cfg, f, singles, outdir):
    if os.path.exists(os.path.join(outdir, f"{stream}_{cfg}_{float(f):g}.json")):
        print(stream, cfg, f, "exists, kept"); return              # a first result is never overwritten
    f, singles = float(f), singles == "1"; t0 = time.process_time()
    quiet = lambda: contextlib.redirect_stdout(io.StringIO())
    aud = {}
    with quiet():
        oth_out = R.run_stream(view(OTHER[stream]), "ML", T.context(cfg, f), aud)
    mine = {o["id"] for o in view(stream)}
    pool = {n: (g, feat(g)) for n, g in aud["lib"].items() if n[1:].split("_")[0] not in mine}
    cache, omap, used, rows, items_info = {}, {}, {}, [], {}

    def probe(i, o, tab, lib, meta, active):
        l3pc_fast.MEMO.clear()
        items = [(c, lib[c]) for c in active]; sh = [[] for _ in range(NSH)]; oth = []
        row = {"i": i, "id": o["id"], "NONE": solve_with(o, [], cfg, f), "one": [], "ident": []}
        for c, g in items:
            if c not in omap:
                cg = time.process_time()
                with T.borrowed([g], Q):
                    for k in range(NSH):
                        shadow(c, g, k, cache)
                GCPU[0] += time.process_time() - cg
                omap[c] = matched_other(g, pool, used)
                z, r, d, _ = feat(g)
                items_info[c] = {"size": z, "selfref": r, "dl": d, "shadow": [None if cache[c, k] is None else feat(cache[c, k])[:3] for k in range(NSH)],
                                 "other": None if omap[c] is None else [omap[c], *pool[omap[c]][1][:3]]}
            S = [cache[c, k] for k in range(NSH)]
            for k in range(NSH):
                if S[k] is not None:
                    sh[k].append((f"{c}", S[k]))
            if omap[c] is not None:
                oth.append((c, pool[omap[c]][0]))
            if singles:
                row["ident"].append([identity(o, g), [None if z is None else identity(o, z) for z in S]])
                row["one"].append([c, solve_with(o, [(c, g)], cfg, f), [None if s is None else solve_with(o, [(c, s)], cfg, f) for s in S],
                                   None if omap[c] is None else solve_with(o, [(c, pool[omap[c]][0])], cfg, f)])
        row["OWN"] = solve_with(o, items, cfg, f); row["SHADOW"] = [solve_with(o, x, cfg, f) for x in sh]; row["OTHER"] = solve_with(o, oth, cfg, f)
        row["n"] = [len(items), [len(x) for x in sh], len(oth)]
        rows.append(row)
    ctx = T.context(cfg, f)
    with quiet():
        out = R.run_stream(view(stream), "ML", ctx, None, probe)
    same = sum(r["OWN"]["a"] == t["apps"] and r["OWN"]["s"] == t["struct"] for r, t in zip(rows, out))
    os.makedirs(outdir, exist_ok=True)
    dst = os.path.join(outdir, f"{stream}_{cfg}_{f:g}.json")
    json.dump({"stream": stream, "cfg": cfg, "factor": f, "k": T.K, "singles": singles, "rows": rows, "items": items_info, "gen": {**GEN, "cpu": round(GCPU[0], 3)}, "same_as_engine": same,
               "engine": [[t["id"], t["struct"], t["apps"], [v for _, v in t["predictions"]] if t["struct"] else None] for t in out], "book": {a: bookkeeping(stream, cfg, f, a) for a in ("ML", "MLRESET")},
               "other_acquisition_work": sum(t["apps"] for t in oth_out), "unknown": sum(1 for r in rows for z in [r["NONE"], r["OWN"], r["OTHER"], *r["SHADOW"]] if z.get("unk")),
               "opened": sorted(x for x in T.OPENED if "/results/" in x or "judge" in x)},
              open(dst + ".part", "w")); os.replace(dst + ".part", dst)
    print(f"{stream} {cfg} x{f:g} same {same}/{len(out)} items {len(items_info)} shadows made {GEN['made']} failed {GEN['failed']} tries {GEN['tries']} cpu {time.process_time() - t0:.0f}", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:6])
