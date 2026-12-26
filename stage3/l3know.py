"""AR42: the minimal knowledge representation (contract results/L3/L3_AR42_CONTRACT.md).

Three things are kept apart (AR41 verdict):
  structure  an executable function, identified by the hash of its canonical spec (immutable; a new function is a new id)
  claim      "structure S explains target T" (T = the task the knowledge came from), with its evidence, scope and a
             version; a revision makes a new version of the claim on T pointing to another structure
  ground     the evidence that a NEW task bears on T. A revision of the claim on T is grounded only if (1) the new task's
             labels identify the structure: through the relation the new task's law applies to it, exactly one L2 (<= 4)
             class reproduces every observed label; and (2) the link to T is specific: T is the only claim in the
             library that the identified structure could revise (it reproduces that claim's evidence, differs from its
             current structure, and the task's labels do not already fit that structure). Otherwise the new task shows
             that the structure is usable there, not what T computes: the structure is kept as the task's own knowledge
             and the claim on T is unchanged.
Dependencies: a law that uses a library entry depends on its structure (the inline spec it was verified with; never
invalidated by a claim revision) and on its claim (the entry key; followed when its own evidence allows) - the ingest
rules of C40c (l3ar_axiom.ingest_recursive with RIPPLE_KEEP_*). Everything here is pure data / pure functions."""
import hashlib, json
import l3s5_axiom as X

KMAX = 4


def structure_id(spec):
    return "s" + hashlib.sha256(json.dumps(spec, sort_keys=True, default=repr).encode()).hexdigest()[:12]


def identifying_classes(xs, ys, rel, stop=2):
    """number of L2 (<= KMAX) classes s over xs with rel(x, s(x)) = y at every observed point (stops at `stop`)"""
    rel = X._lit(rel) if isinstance(rel, str) else rel
    n = 0
    for s, sz, v in X.enum_terms([("x", tuple(xs))], lambda s, i: X.ev_x(s, xs[i]), KMAX):
        if any(z is None for z in v):
            continue
        if all(X.ev_xr(rel, xs[i], v[i]) == ys[i] for i in range(len(xs))):
            n += 1
            if n >= stop:
                break
    return n


def grounded(law, structure, obs_all, claims=None):
    """(ok, info): is the claim revision carried by this task's law grounded in its observations?"""
    same = lambda a, b: json.dumps(a, sort_keys=True, default=repr) == json.dumps(b, sort_keys=True, default=repr)
    if not isinstance(law, dict) or law.get("form") != "C1" or not same(law.get("concept"), structure):
        return False, {"reason": "law is not a relation over the structure"}
    pts = {}
    for x, y in obs_all:
        if y is not None:
            pts.setdefault(x, y)
    xs = list(pts); ys = [pts[x] for x in xs]
    k = identifying_classes(xs, ys, law["t"])
    info = {"identifying_classes": k, "points": len(xs)}
    if k != 1 or claims is None:
        return k == 1, info
    tg = targets(structure, claims, xs, ys)
    info["targets"] = tg
    return len(tg) == 1, info


def targets(structure, claims, xs, ys):
    """the claims this evidence could revise: claims whose own evidence the identified structure reproduces, whose
    current structure differs from it on that evidence or on the task's points, and which the task's labels do not
    already fit through any relation (<= 3) over their current structure. More than one = the link is ambiguous."""
    import l3s7_axiom as S7
    p2 = S7.predictor(structure)
    sv = [_safe(p2, x) for x in xs]
    out = []
    for tgt, spec, ev in claims:
        if not ev:
            continue
        if any(_safe(p2, x) != y for x, y in ev):
            continue
        pg = S7.predictor(spec)
        zg = tuple(_safe(pg, x) for x in xs)
        if zg == tuple(sv) and all(_safe(pg, x) == _safe(p2, x) for x, _ in ev):
            continue                                          # the same function here: nothing to revise
        if all(z is not None for z in zg) and any(
                t not in ("u", "x") for t, s, v in X.matches([("u", tuple(xs)), ("r", zg)],
                                                            lambda t, i: X.ev_xr(t, xs[i], zg[i]), 3, tuple(ys))):
            continue                                          # the task does not speak against this claim
        out.append(tgt)
    return sorted(set(out))


def _safe(p, x):
    try:
        return p(x)
    except Exception:
        return None


def cycles(library, refs):
    """number of library entries on a dependency cycle (refs: spec -> set of ids)"""
    ids = {e["id"] for e in library}
    g = {e["id"]: [r for r in refs(e["spec"]) if r in ids and r != e["id"]] for e in library}
    self_loops = sum(e["id"] in refs(e["spec"]) for e in library)
    color, on = {}, set()

    def dfs(u):
        color[u] = 1
        for w in g.get(u, []):
            if color.get(w) == 1:
                on.add(w)
            elif not color.get(w):
                dfs(w)
        color[u] = 2
    for u in g:
        if not color.get(u):
            dfs(u)
    return len(on) + self_loops


# ---------- AR43 P0: competing hypotheses on one target ----------
HYP_MAX = 3        # hypotheses kept per target (the original + 2 competitors); more are dropped (resource budget)


def base_target(i):
    for suf in (".rev", ".relink", ".struct"):
        while i.endswith(suf):
            i = i[: -len(suf)]
    return i


def contests(library):
    """{orig id: [competitor entries]} for error revisions not yet resolved (pure data scan)"""
    resolved = {(e.get("unit") or {}).get("resolves") for e in library if (e.get("unit") or {}).get("resolves")}
    ids = {e["id"] for e in library}
    out = {}
    for e in library:
        u = e.get("unit") or {}
        if u.get("revises") and u.get("revision_kind") == "error":
            o = u["revises"].split(":")[-1]
            if o in ids and o not in resolved:
                out.setdefault(o, []).append(e)
    return out


def distinguishing_point(specs, candidates):
    """the first candidate input where the hypotheses do not all agree (all defined there)"""
    import l3s7_axiom as S7
    ps = [S7.predictor(sp) for sp in specs]
    for x in candidates:
        v = [_safe(p, x) for p in ps]
        if all(z is not None for z in v) and len(set(map(repr, v))) > 1:
            return x, v
    return None, None
