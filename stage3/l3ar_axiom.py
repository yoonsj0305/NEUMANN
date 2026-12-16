"""AR1 (contract results/L3/L3_AR1_CONTRACT.md): autonomous axiom revision on the common computation substrate.
rivals_critique  H2: rival laws come from the same enumerator the search uses (L2 <= 3 over x, C1 <= 3 over each usable
                 knowledge item): they reproduce every labelled observation and predict differently on unlabelled
                 inputs U. The input where most rivals disagree with the law is queried; an answer that contradicts
                 the law refutes it, otherwise the rivals it contradicts are removed. Rivals left when the query cap is
                 reached -> unresolved (the task answer becomes UNKNOWN; the hypothesis is kept as knowledge).
revise           H3: a task no knowledge explains -> for each knowledge item G with stored evidence, alternatives G' of
                 G's own form (L2, or C1 over G's own premise) that reproduce G's evidence and differ from G on this
                 task; a C1 over G' that explains this task is the revised candidate (checked by rivals_critique by the
                 caller). Error vs scope: G and G' differ inside G's evidence scale -> error, only beyond -> scope.
ingest           later sessions: an "error" revision supersedes G; dependents of G (C1 premise = G) are relinked to G'
                 and re-checked on their own evidence (inconsistent dependents are dropped as invalidated).
No family names, no domain branches outside input construction (l3s15_axiom.low / l3s13_axiom.candidates)."""
import random, time
import loop2
import l3s5_axiom as X, l3s7_axiom as S7, l3s13_axiom as K13, l3s15_axiom as C15

R, NU, KMAX, CAP_L2, CAP_C1, NALT, NEVID = 8, 32, 3, 30000, 20000, 32, 64
CALLS = {"rivals": 0, "alternatives": 0}        # AR2 G7 instrumentation: the AR1 enumerators


def _safe(p, x):
    try:
        return p(x)
    except Exception:
        return None


def _differs(v, lu):
    return any(a is not None and a != b for a, b in zip(v, lu))


def unlabelled(obs, dom):
    xs = [x for x, _ in obs.all]
    have = set(xs)
    pool = sorted(set(C15.low(dom)) | set(K13.candidates(dom, xs)), key=repr)
    pool = [p for p in pool if p not in have]
    return random.Random(15).sample(pool, min(NU, len(pool))), max(K13.scale(x) for x in xs)


def _rivals(xs, ys, U, lu, knowledge):
    """the enumerator's own hypotheses that fit (xs, ys) and differ from the law on U"""
    CALLS["rivals"] += 1
    n, P, out = len(xs), list(xs) + list(U), []
    for t, s, v in X.enum_terms([("x", tuple(P))], lambda t, i: X.ev_x(t, P[i]), KMAX, cap=CAP_L2):
        if v[:n] == ys and _differs(v[n:], lu):
            out.append(({"form": "L2", "t": X._r(t), "size": s}, v[n:]))
            if len(out) >= R:
                return out
    for key, cs in knowledge:
        z = S7.predictor(cs)
        zs = tuple(_safe(z, p) for p in P)
        if any(a is None for a in zs[:n]):
            continue
        for t, s, v in X.enum_terms([("u", tuple(P)), ("r", zs)], lambda t, i: X.ev_xr(t, P[i], zs[i]), KMAX, cap=CAP_C1):
            if v[:n] == ys and "'r'" in repr(t) and _differs(v[n:], lu):
                out.append(({"form": "C1", "concept_family": key, "concept": cs, "t": X._r(t), "size": s}, v[n:]))
                if len(out) >= R:
                    return out
    return out


def _contradicts(v, y, c, m_obs):
    if y is None:
        return False
    if v is None:
        return not C15._big(y) and K13.scale(c) <= m_obs
    return v != y


def rivals_critique(spec, obs, dom, knowledge, cap=None):
    t0 = time.process_time()
    U, m_obs = unlabelled(obs, dom)
    pred = S7.predictor(spec)
    lu = [_safe(pred, u) for u in U]
    xs = [x for x, _ in obs.all]; ys = tuple(y for _, y in obs.all)
    q0 = obs.queries
    state = {"U": len(U)}
    # law-semantic distinguishing input (SR15): undefined inside the scale it already claims
    for i, u in enumerate(U):
        if lu[i] is None and K13.scale(u) <= m_obs:
            y = obs.y(u)
            if _contradicts(lu[i], y, u, m_obs):
                return _out(u, 1, obs.queries - q0, state | {"state": "refuted: undefined inside its scale"}, t0)
    rv = _rivals(xs, ys, U, lu, knowledge)
    state["rivals"] = len(rv)
    asked = set()
    while rv:
        score = {}
        for _, v in rv:
            for i, a in enumerate(v):
                if i not in asked and a is not None and a != lu[i]:
                    score[i] = score.get(i, 0) + 1
        if not score:
            break
        i = max(score, key=lambda j: (score[j], -K13.scale(U[j]), -j))
        asked.add(i)
        if cap is not None and obs.queries >= cap and U[i] not in obs.known:
            state["unresolved"] = len(rv)
            return _out(None, len(asked), obs.queries - q0, state | {"state": "unresolved rivals (query cap)"}, t0)
        y = obs.y(U[i])
        if y is None:
            rv = [r for r in rv if r[1][i] is None]
            continue
        if _contradicts(lu[i], y, U[i], m_obs):
            return _out(U[i], len(asked), obs.queries - q0, state | {"state": "refuted by a rival's distinguishing input"}, t0)
        rv = [r for r in rv if r[1][i] == y]
    state["state"] = "rivals resolved" if state["rivals"] else "no rival in the enumerator"
    return _out(None, len(asked), obs.queries - q0, state, t0)


def _out(cx, n, q, state, t0):
    return {"refuted": cx is not None, "cx": cx, "points": n, "queries": q, "neighbours_consistent": 0, "max_scale": None,
            "unresolved": state.get("unresolved", 0), "state": state, "cpu": round(time.process_time() - t0, 3)}


# --------------------------------------------------------------------------------------------- revision (H3)
def evidence(unit):
    return [(_tup(x), _tup(y)) for x, y in (unit or {}).get("evidence_points", [])]


def _tup(v):
    return tuple(_tup(a) for a in v) if isinstance(v, list) else v


def _alternatives(G, EG, xs_task):
    """alternatives of G's own form reproducing G's evidence and differing from G on this task's inputs"""
    CALLS["alternatives"] += 1
    xg, yg = [x for x, _ in EG], tuple(y for _, y in EG)
    zG = S7.predictor(G)
    gt = tuple(_safe(zG, x) for x in xs_task)
    P, n, out = xg + list(xs_task), len(xg), []
    if G.get("form") == "C1":
        z = S7.predictor(G["concept"])
        zs = tuple(_safe(z, p) for p in P)
        if any(a is None for a in zs):
            return out
        gen = ((t, s, v, "C1") for t, s, v in X.enum_terms([("u", tuple(P)), ("r", zs)], lambda t, i: X.ev_xr(t, P[i], zs[i]), KMAX, cap=CAP_C1))
    else:
        gen = ((t, s, v, "L2") for t, s, v in X.enum_terms([("x", tuple(P))], lambda t, i: X.ev_x(t, P[i]), KMAX, cap=CAP_L2))
    for t, s, v, f in gen:
        if v[:n] == yg and v[n:] != gt and all(a is not None for a in v[n:]):
            sp = {"form": "L2", "t": X._r(t), "size": s} if f == "L2" else dict(G, t=X._r(t), size=s)
            out.append((sp, v[n:]))
            if len(out) >= NALT:
                break
    return out


def revise(obs, dom, library_units):
    """library_units: [(key, spec, unit)]. Returns candidates [(cost, law_spec, revised_spec, key)] best first."""
    xs = [x for x, _ in obs.all]; ys = tuple(y for _, y in obs.all)
    cands = []
    for key, G, unit in library_units:
        EG = evidence(unit)
        if not EG or G.get("form") not in ("L2", "C1"):
            continue
        for Gp, zs in _alternatives(G, EG, xs):
            for t, s, v in X.enum_terms([("u", tuple(xs)), ("r", tuple(zs))], lambda t, i: X.ev_xr(t, xs[i], zs[i]), KMAX, cap=CAP_C1):
                if v == ys and "'r'" in repr(t):
                    law = {"form": "C1", "concept_family": "rev:" + key, "concept": Gp, "t": X._r(t), "size": s}
                    cands.append((Gp.get("size", 0) + s, law, Gp, key))
                    break
    cands.sort(key=lambda c: (c[0], repr(c[1])))
    return cands


def revision_kind(G, Gp, EG, dom):
    mG = max(K13.scale(x) for x, _ in EG)
    W = [p for p in C15.low(dom) if K13.scale(p) <= mG] + [x for x, _ in EG]
    zg, zp = S7.predictor(G), S7.predictor(Gp)
    return "error" if any(_safe(zg, p) != _safe(zp, p) for p in W) else "scope"


LC_RIPPLE = True   # AR11 R: False = the RIP0 control (LC dependents keep the superseded operation)
RIPPLE_RECURSIVE = False   # AR15 fix: the dependency closure is followed to any depth (Codex AUDIT: nested dependents)


def refs(sp):
    """AR15: library ids a law depends on, at any nesting depth (C1 concepts and LC operations)"""
    ids = set()
    if not isinstance(sp, dict):
        return ids
    if sp.get("form") == "C1":
        ids.add(sp.get("concept_family", "").split(":")[-1]); ids |= refs(sp.get("concept"))
    elif sp.get("form") == "LC":
        for n, s2 in sp.get("ops", {}).items():
            ids.add(n.split(":")[-1]); ids |= refs(s2)
    return ids


def rebuild(sp, M):
    """AR15: replace every dependency listed in M {old id: (new id, new spec)} at any depth"""
    if not isinstance(sp, dict):
        return sp
    if sp.get("form") == "C1":
        k = sp.get("concept_family", "").split(":")[-1]
        if k in M:
            return dict(sp, concept=M[k][1], concept_family="lib:" + M[k][0])
        return dict(sp, concept=rebuild(sp.get("concept"), M))
    if sp.get("form") == "LC":
        t, ops = sp["t"], {}
        for n, s2 in sp["ops"].items():
            k = n.split(":")[-1]
            if k in M:
                nn = "lib:lib:" + M[k][0]
                t = t.replace(repr(n), repr(nn)); ops[nn] = M[k][1]
            else:
                ops[n] = rebuild(s2, M)
        return dict(sp, t=t, ops=ops)
    return sp


def ingest_recursive(library):
    """AR15: error revisions supersede originals; every law whose dependency closure reaches a superseded or rebuilt law
    is rebuilt (any depth, in dependency order) and kept only if it reproduces its own evidence; a law depending on an
    invalidated law is invalidated. Also labels laws depending on a HYPOTHESIS (unconfirmed) memory."""
    by_id = {e["id"]: e for e in library}
    log, M, invalid, drop = [], {}, set(), set()
    for r in library:
        u = r.get("unit") or {}
        if u.get("revises") and u.get("revision_kind") == "error":
            orig = u["revises"].split(":", 1)[-1]
            M[orig] = (r["id"], r["spec"])
            if orig in by_id:
                drop.add(orig)
            log.append(["superseded", orig, r["id"]])
    pending = [e for e in library if e["id"] not in drop]
    done, out = {}, []
    for _ in range(len(pending) + 1):
        progress = False
        for e in pending:
            if e["id"] in done:
                continue
            R = refs(e["spec"]) & set(by_id)
            if any(k in by_id and k not in done and k not in drop and k != e["id"] for k in R):
                continue                                   # a dependency is not settled yet
            progress = True
            if R & invalid:
                invalid.add(e["id"]); done[e["id"]] = None; log.append(["invalidated", e["id"], sorted(R & invalid)]); continue
            if not (refs(e["spec"]) & set(M)):
                done[e["id"]] = e; continue
            new = rebuild(e["spec"], M)
            EG = evidence(e.get("unit"))
            p = S7.predictor(new)
            if EG and all(_safe(p, x) == y for x, y in EG):
                M[e["id"]] = (e["id"], new); done[e["id"]] = dict(e, spec=new)
                log.append(["relinked", e["id"], sorted(refs(e["spec"]) & set(M))])
            else:
                invalid.add(e["id"]); done[e["id"]] = None; log.append(["invalidated", e["id"], sorted(refs(e["spec"]) & set(M))])
        if not progress:
            break
    hyp = {e["id"] for e in library if (e.get("unit") or {}).get("epistemic") == "HYPOTHESIS"}
    for e in pending:
        d = done.get(e["id"], e) if e["id"] in done else e
        if d is None:
            continue
        hd = sorted(refs(d["spec"]) & hyp)
        if hd:
            d = dict(d, unit=dict(d.get("unit") or {}, hypothesis_dependent=hd)); log.append(["hypothesis-dependent", e["id"], hd])
        out.append(d)
    return out, log


def ingest(library):
    if RIPPLE_RECURSIVE:
        return ingest_recursive(library)
    """apply revisions recorded in a library: error revisions supersede the original; dependents are relinked to the
    revised law and kept only if they still reproduce their own evidence. Returns (entries, log)."""
    by_id = {e["id"]: e for e in library}
    revs = [e for e in library if (e.get("unit") or {}).get("revises")]
    log, drop, relink = [], set(), {}
    for r in revs:
        u = r["unit"]; orig = u["revises"].split(":", 1)[-1]
        if u.get("revision_kind") == "error":
            relink[orig] = r
            if orig in by_id:
                drop.add(orig)
            log.append(["superseded", orig, r["id"]])
    out = []
    for e in library:
        if e["id"] in drop:
            continue
        sp = e["spec"]
        if sp.get("form") == "C1" and sp.get("concept_family", "").split(":", 1)[-1] in relink:
            r = relink[sp["concept_family"].split(":", 1)[-1]]
            new = dict(sp, concept=r["spec"], concept_family="lib:" + r["id"])
            EG = evidence(e.get("unit"))
            p = S7.predictor(new)
            if EG and all(_safe(p, x) == y for x, y in EG):
                out.append(dict(e, spec=new)); log.append(["relinked", e["id"], r["id"]])
            else:
                log.append(["invalidated", e["id"], r["id"]])
            continue
        if sp.get("form") == "LC" and LC_RIPPLE:          # AR10 C: a law using a superseded acquired operation
            hit = {n: relink[n.split(":")[-1]] for n in sp.get("ops", {}) if n.split(":")[-1] in relink}
            if hit:
                t, ops = sp["t"], dict(sp["ops"])
                for n, r in hit.items():
                    nn = "lib:lib:" + r["id"]
                    t = t.replace(repr(n), repr(nn)); ops.pop(n); ops[nn] = r["spec"]
                new = dict(sp, t=t, ops=ops)
                EG = evidence(e.get("unit"))
                p = S7.predictor(new)
                if EG and all(_safe(p, x) == y for x, y in EG):
                    out.append(dict(e, spec=new)); log.append(["relinked", e["id"], [r["id"] for r in hit.values()]])
                else:
                    log.append(["invalidated", e["id"], [r["id"] for r in hit.values()]])
                continue
        out.append(e)
    return out, log


# ---------------------------------------------------------------- AR15 P0-B: structural properties from observation
PROPS = {}


def _ap(f, *a):
    try:
        return f(*a)
    except Exception:
        return None


def acquire_order(dom, vals):
    """the first binary operation observed idempotent, commutative and associative on samples (OBSERVED); its order
    a <= b iff op(a, b) == b. None if no operation qualifies."""
    r = random.Random("AR15-order/" + dom)
    B = loop2.BINARY
    for name in B:
        f = B[name]
        ok, n = True, 0
        for _ in range(400):
            a, b, c = r.choice(vals), r.choice(vals), r.choice(vals)
            ab = _ap(f, a, b)
            if ab is None:
                continue
            n += 1
            if _ap(f, a, a) != a or _ap(f, b, a) != ab:
                ok = False; break
            bc = _ap(f, b, c)
            l, rr = (_ap(f, ab, c), _ap(f, a, bc)) if bc is not None else (None, None)
            if l is not None and rr is not None and l != rr:
                ok = False; break
        if ok and n >= 100:
            return name
    return None


def acquire_props(dom, vals):
    """per-operation monotonicity w.r.t. the observed order, checked on sampled comparable pairs (OBSERVED; REFUTED by one
    counterexample). Returns {"order", "mono": [ops], "refuted": {op: counterexample}, "pairs", "cpu", "leq"}"""
    if dom in PROPS:
        return PROPS[dom]
    t0 = time.process_time()
    order = acquire_order(dom, vals)
    out = {"order": order, "mono": [], "refuted": {}, "pairs": 0}
    if order is None:
        out["cpu"] = round(time.process_time() - t0, 4); PROPS[dom] = out; return out
    f = loop2.BINARY[order]
    leq = lambda a, b: a is not None and b is not None and _ap(f, a, b) == b
    r = random.Random("AR15-mono/" + dom)
    pairs = []
    for _ in range(20000):
        a, b = r.choice(vals), r.choice(vals)
        j = _ap(f, a, b)
        if j is not None and a != j:
            pairs.append((a, j))                  # a <= join(a, b)
        if len(pairs) >= 300:
            break
    out["pairs"] = len(pairs)
    for name, g in loop2.UNARY.items():
        cx = next(((a, b) for a, b in pairs if _ap(g, a) is not None and _ap(g, b) is not None and not leq(_ap(g, a), _ap(g, b))), None)
        if cx:
            out["refuted"][name] = repr(cx)
        else:
            out["mono"].append(name)
    for name, g in loop2.BINARY.items():
        cx = None
        for (a, b), (c, d) in zip(pairs, pairs[1:] + pairs[:1]):
            for p_, q_ in (((a, c), (b, c)), ((c, a), (c, b)), ((a, c), (b, d))):
                x, y = _ap(g, *p_), _ap(g, *q_)
                if x is not None and y is not None and not leq(x, y):
                    cx = (p_, q_); break
            if cx:
                break
        if cx:
            out["refuted"][name] = repr(cx)
        else:
            out["mono"].append(name)
    out["leq"] = leq
    out["cpu"] = round(time.process_time() - t0, 4)
    PROPS[dom] = out
    return out


def term_ops(t):
    """operation names in a term (tuple or its repr)"""
    import ast
    if isinstance(t, str):
        if t in ("x", "y", "u", "r"):
            return set()
        try:
            t = ast.literal_eval(t)
        except Exception:
            return set()
        if isinstance(t, str):
            return set()
    out = {t[0]}
    for a in t[1:]:
        out |= term_ops(a)
    return out


def witness(fit, leq):
    """first fit pair (x <= x', y not <= y'): the target is not monotone (REFUTED, the pair is the certificate)"""
    for i, (x, y) in enumerate(fit):
        for j, (x2, y2) in enumerate(fit):
            if i != j and leq(x, x2) and not leq(y, y2):
                return x, x2
    return None
