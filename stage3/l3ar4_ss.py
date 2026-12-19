"""AR4 B: the semantic space as the common substrate of discovery, verification and revision
(contract results/L3/L3_AR4_CONTRACT.md, step B; amendment 1 fixes the details).

P = Q + U. Q = the labelled inputs (all of them when there are few; otherwise a CEGIS subset grown by observed
counterexamples). U = the first m points of the fixed unlabelled pool (the same pool order as the STD-INC baseline).
- exact fragments (term families): L2 and C1 (one per memory item) are enumerated once over P with observational
  equivalence on P; their classes consistent with the labels are kept with their values on U.
- search fragments (NEUMANN families): one UCS pass collects the first fitting law of every other family below L(D)
  (L1, L3, L4r, L4x, K..., C2) in cost order until a CPU deadline; their values on U come from their predictors.
Verification: the candidates (classes and laws) disagree on a point of U -> that point is queried; a label inside P only
filters candidates. Candidates that agree on P but are different laws are compared exhaustively on a bounded domain:
PROVEN-EQ(bounded) or a computed distinguishing input that joins U (counterexample-guided scope extension).
States: VERIFIED(P) / HYPOTHESIS (a fragment or the collection was cut) / UNKNOWN (classes disagree after the cap) /
UNSOLVED."""
import json, math, random, time
import loop2, loop3
import l3s5_axiom as X, l3s6_axiom as Z, l3s7_axiom as S7, l3s8_axiom as E8
import l3s11_axiom as K11, l3s12_axiom as K12, l3s13_axiom as K13, l3s15_axiom as C15

M_POOL, QMAX, DEADLINE_SHARE = 8, 24, 0.5
STATS = {}
ABLATE = set()          # ablation arms: family names removed (L1, L3, L4r, L4x, K, C2, C1, PROOF)
EVIDENCE_K = False      # AR7 P0 (I7E2): the lazy K family runs when every waiting law failed the evidence
EVIDENCE_ALL = False    # AR7 P0: every valid observation constrains every candidate and the returned law
SEMANTIC = False        # AR5 E-A: labels outside the executor's range or undefined targets are not evidence
SINGLE_RULE = False     # AR5 E-A: an answer never tested by a label is HYPOTHESIS (external UNKNOWN)
NO_RESEARCH = False     # AR7 deletion test: no re-search of the search fragments while some candidate still explains
PROBE_UNTESTED = False  # AR7 P1: falsification probes only for an answer no discriminating label has tested yet
LAZY_CHAIN = False      # AR7 P1: the search asks for recursion-chain labels only when nothing explains the task
LOW_FIRST = False       # AR5 E-A (SS6): probe the scale below the observed inputs first (ascending), then above
PROBES = 0              # falsification probes: unused verification queries test the answer beyond the observed scale
LC = False             # AR10 C: acquired laws as composable operations (fragment LC) when the exact fragments explain nothing
LC_K = 3
ABSENCE_CERT = False   # AR14 A: within a task, a complete failed run of the C2 / K procedure is a certificate of absence
CERTS = {}             # family -> bound it was proven under (inf = no bound); reset at every task start by the worker
TRACE = False          # AR13 A: record-only trace of the search (families, levels, C2/K, passes) and the coverage probe
LC_FIRST = False       # AR11 B: the acquired representation is tried first (learned strategy or the fixed F11 control)
GATE_ALL = False       # AR8 D (D8G): every search family (L1, L4x, C2, K) builds only laws shorter than the explanation in hand
GATE = [None]          # the current bound (read by the worker's C2 fit)
VIRTUAL_RANK = False   # AR8 C (V8b): a law built on predicted labels ranks after the laws built on real labels until a
VKEYS, VTESTED = set(), set()   # real discriminating label has tested it (keys of virtual-built laws / of tested ones)
CHAIN_VIRTUAL = False  # AR8 C (C8V): chain labels predicted by the shortest explanation in hand, not asked
CHAIN_GATE = False     # AR8 C (C8M): chain labels only while the chain family can still be the shortest explanation
LAZY_K = False          # the K family (invented constants) runs only when nothing else explains the task
TARGETED = False        # re-search only the families whose law was refuted (the others keep their first fitting law)


class LazyConsts:
    def __init__(self, make, sized=False):
        self.make, self.v, self.sized, self.lim = make, None, sized, None

    def get(self):
        if self.sized:                                  # AR31: invent only constants that can enter a law below the bound
            lim = _const_limit()
            if self.v is None or (self.lim is not None and (lim is None or lim > self.lim)):
                t = time.process_time()
                self.v = self.make(lim); self.lim = lim
                CONSTS_CPU[0] += time.process_time() - t
                CONSTS_LIM.append(lim)
            return [c for c in self.v if lim is None or c[2] <= lim]
        if self.v is None:
            t = time.process_time()
            self.v = self.make()
            CONSTS_CPU[0] += time.process_time() - t      # AR30 timing
        return self.v


CONSTS_LIM = []


def _const_limit():
    """AR31: a K law costs TAG + tbits(t) + tbits(c) with t at least one node and a constant term of enumeration size s
    at least s + 1 nodes; only constants with (s + 2) * bits-per-node + TAG < K_BOUND can enter a law below the bound"""
    bound = Z.K_BOUND if Z.K_BOUND is not None else CUR_LD[0]   # without an explanation in hand: the data's own length
    if bound is None:                                              # (solve keeps only candidates with L < LD(obs))
        return None
    b = S7.tbits("x")
    return int(math.floor((bound - S7.TAG) / b - 2 - 1e-9))


CUR_LD = [None]


CONSTS_CPU = [0.0]


def _consts(c):
    return c.get() if isinstance(c, LazyConsts) else c


def family(spec):
    f = spec["form"]
    if f in ("L3", "L4r"):
        return f"{f}[{spec['h']}]"
    if f in ("K2", "K4"):
        return "K"
    return f


def pool(dom, xs, m):
    """the STD-INC pool order (harness std_pool), first m points"""
    p = sorted(set(C15.low(dom)) | set(K13.candidates(dom, xs)), key=repr)
    p = [q for q in p if q not in set(xs)]
    return random.Random(15).sample(p, min(96, len(p)))[:m]


def bounded(dom):
    """bounded exhaustive domain for semantic equality checks"""
    if dom == "rel":
        return [(n, mk) for n in (1, 2, 3) for mk in range(1 << (n * n))]
    if dom == "nat":
        return list(range(0, 300))
    out = [()]
    for n in range(1, 5):
        def rec(pre, k):
            if k == 0:
                out.append(tuple(pre)); return
            for a in range(4):
                rec(pre + [a], k - 1)
        rec([], n)
    return out


def evidence_conflict(spec, obs):
    """the first valid observation (label defined and representable) the law does not reproduce, or None"""
    p = S7.predictor(spec)
    for x, y in list(obs.known.items()):
        if y is None or C15._big(y):
            continue
        if _safe(p, x) != y:
            return x
    return None


def larger(dom, xs, k=96, seed=4):
    """random inputs beyond the observed scale (refutation search, not proof)"""
    r = random.Random(seed)
    m = max(K13.scale(x) for x in xs)
    out = []
    for _ in range(k):
        if dom == "rel":
            n = r.randrange(max(4, m), max(4, m) + 3)
            out.append((n, r.getrandbits(n * n)))
        elif dom == "nat":
            out.append(r.randrange(max(300, m), max(100000, 4 * m)))
        else:
            al = sorted({a for x in xs for a in x}) or [0, 1, 2, 3]
            out.append(tuple(r.choice(al) for _ in range(r.randrange(max(5, m), max(5, m) + 8))))
    return out


def _safe(p, x):
    try:
        return p(x)
    except Exception:
        return None


# ---------------------------------------------------------------- exact fragments
def vs_fragment(obs, leaves_of, k, cap, make_spec, U, leaf_ok):
    """classes of the fragment consistent with every observation: [(spec, values on U)], cut flag"""
    lab = [x for x, _ in obs.all]
    small = len(lab) <= QMAX
    Q = list(dict.fromkeys(lab)) if small else list(dict.fromkeys(E8.spread([x for x, _ in obs.fit], E8.NQ)))
    Uq = [u for u in U if u not in obs.known]
    for _ in range(E8.MAXIT):
        P = Q + Uq
        leaves = leaves_of(P, len(Q))
        if leaves is None:
            return [], False
        ys = tuple(obs.y(q) for q in Q)
        n = len(Q)
        names = [nm for nm, _ in leaves]
        ev = (lambda t, i: X.ev_x(t, P[i])) if names == ["x"] else (lambda t, i: X.ev_xr(t, P[i], leaves[1][1][i]))
        c0 = X.CAP_HITS[0]
        cls = [(make_spec(t, s), v[n:]) for t, s, v in X.matches(leaves, ev, k, ys, cap) if leaf_ok(t)]
        cut = X.CAP_HITS[0] != c0
        if small:
            return [(sp, dict(zip(Uq, vu))) for sp, vu in cls], cut
        grown = False
        out = []
        for sp, vu in cls:
            cx = E8.first_fail(sp, obs)
            if cx is None:
                out.append((sp, dict(zip(Uq, vu))))
            elif cx not in Q:
                Q.append(cx); grown = True; STATS["vs_regrow"] = STATS.get("vs_regrow", 0) + 1
                break
        if not grown:
            return out, cut
    return [], True


def _k_below(bound, extra, kmax):
    """AR11 B: largest term size whose shortest law (size s -> at least s + 1 nodes) is still below the bound"""
    if bound is None:
        return kmax
    nb = S7.tbits("x")
    return min(kmax, int((bound - S7.TAG - extra) / nb - 1e-9) - 1)


BIDIR = {"on": False, "k_up": 2, "d_down": 3, "dom": None}   # AR38 (engine option bidir): candidate generator only


def bidir_candidates(obs, U):
    """AR38: one more L2 candidate reaching past the exact fragment's size bound (upward <= k_up, downward <= d_down
    through acquired preimage laws, values and intervals); verified like every other candidate"""
    import l3bidir2, l3laws_data
    laws = {tuple(k.split("/")): v for k, v in l3laws_data.LAWS.get(BIDIR["dom"], {}).items()}
    if not laws:
        return []
    fit = [(x, y) for x, y in obs.fit if y is not None]
    if len(fit) < 2:
        return []
    t0 = time.process_time()
    mk = (BIDIR["dom"], repr(fit), BIDIR["k_up"], BIDIR["d_down"])
    if MEMO and mk in _BIDIR_MEMO:                  # AR46: the preimage search reads only the fit points: same input,
        t = _BIDIR_MEMO[mk]; VIEW_STATS["bidir_memo_hits"] = VIEW_STATS.get("bidir_memo_hits", 0) + 1   # same answer
    else:
        try:
            t = l3bidir2.bidir2([x for x, _ in fit], [y for _, y in fit], laws, True, BIDIR["k_up"], BIDIR["d_down"])
        except Exception:
            t = None
        if MEMO:
            _BIDIR_MEMO[mk] = t
    VIEW_STATS["n_bidir"] = VIEW_STATS.get("n_bidir", 0) + 1
    STATS["bidir_cpu"] = STATS.get("bidir_cpu", 0) + time.process_time() - t0
    if t is None:
        return []
    sp = {"form": "L2", "t": X._r(t), "size": S7.nodes(t) - 1, "src": "bidir"}
    try:
        vals = {u: X.ev_x(t, u) for u in U if u not in obs.known}
        if any(X.ev_x(t, x) != y for x, y in obs.all if y is not None):
            return []                                   # must agree with every observation, like the exact fragment
    except Exception:
        return []
    STATS["bidir_found"] = STATS.get("bidir_found", 0) + 1
    return [(sp, vals)]



def _probe(obs, U, lib):
    """the points on which two library functions are compared: the task's points, the pool, the domain's low inputs,
    and every library function's value on those (one composition level, what LC terms of size <= 3 feed them)"""
    pts0 = obs.fit if MEMO else obs.all                # AR46: given points only (stable within the session)
    base = list(dict.fromkeys([x for x, _ in pts0] + list(U) + (list(C15.low(CUR_DOM)) if CUR_DOM else [])))
    pts = list(base)
    seen = set(map(repr, pts))
    for _, sp in lib:
        p = S7.predictor(sp)
        for x in base:
            v = _safe(p, x)
            if v is not None and repr(v) not in seen and K13.scale(v) <= 64:
                seen.add(repr(v)); pts.append(v)
    return pts


def lib_view(obs, U, lib):
    """AR45: the search view of the library. Entries that compute the same values on the probe set are one structure
    for the search (the first of them, claims before relinked versions before archived structures); every entry stays
    in the library (claims, evidence and versions are untouched)."""
    if not LIB_DEDUP or not lib:
        return lib
    if MEMO:                                           # AR46: the view depends on the library and the given points only
        mk = (tuple(k for k, _ in lib), repr([x for x, _ in obs.fit]), repr(list(U)))
        if mk in _VIEW_MEMO:
            VIEW_STATS["view_memo_hits"] = VIEW_STATS.get("view_memo_hits", 0) + 1
            keep = _VIEW_MEMO[mk]
            return [lib[i] for i in range(len(lib)) if i in keep]
    rank = lambda k: (2 if k in ARCHIVE_KEYS else 1 if k.endswith(".relink") else 0)
    order = sorted(range(len(lib)), key=lambda i: (rank("lib:" + lib[i][0] if not lib[i][0].startswith("lib:") else lib[i][0]), i))
    P = _probe(obs, U, lib)
    keep, seen = set(), set()
    for i in order:
        k, sp = lib[i]
        fp = tuple(repr(_safe(S7.predictor(sp), x)) for x in P)
        if fp in seen:
            continue
        seen.add(fp); keep.add(i)
    out = [lib[i] for i in range(len(lib)) if i in keep]   # original order for the search
    if MEMO:
        _VIEW_MEMO[mk] = keep
    VIEW_STATS["lib_in"] = VIEW_STATS.get("lib_in", 0) + len(lib); VIEW_STATS["lib_view"] = VIEW_STATS.get("lib_view", 0) + len(out)
    return out

def _tick(k, t0):
    VIEW_STATS[k] = round(VIEW_STATS.get(k, 0) + time.process_time() - t0, 4)
    return time.process_time()


def exact_candidates(obs, lib, U, bound=None):
    out, cut = [], False
    t0 = time.process_time()
    lib = lib_view(obs, U, lib)
    t0 = _tick("t_view", t0)
    k2 = _k_below(bound, 0.0, 4)
    cls, c = ([], False) if k2 < 0 else vs_fragment(obs, lambda P, n: [("x", tuple(P))], k2, 150000,
                         lambda t, s: {"form": "L2", "t": X._r(t), "size": s}, U, lambda t: True)
    out += cls; cut |= c
    l2cls = cls
    t0 = _tick("t_l2", t0)
    kc = _k_below(bound, math.log2(max(2, len(lib))), 3)
    c1lib = lib
    if LIB_STAGE and C1_STAGE and STRUCT_KEYS:         # AR45c: relations over structure-only entries (the structures of
        act = [(k, cs) for k, cs in lib if k not in STRUCT_KEYS]    # refuted / superseded claims) only when the rest
        if len(act) < len(lib):                        # gives no relation at all; live competitors stay in stage 1
            c1lib = act
    n_c1 = 0
    for key, cs in ([] if ("C1" in ABLATE or kc < 0) else c1lib):
        z = S7.predictor(cs)

        def leaves_of(P, n, z=z):
            zs = [_safe(z, p) for p in P]
            if any(v is None for v in zs[:n]):
                return None
            return [("u", tuple(P)), ("r", tuple(zs))]
        cls, c = vs_fragment(obs, leaves_of, kc, 150000,
                             lambda t, s, key=key, cs=cs: {"form": "C1", "concept_family": key, "concept": cs, "t": X._r(t), "size": s},
                             U, lambda t: t not in ("u", "x"))
        out += cls; cut |= c; n_c1 += len(cls)
    if c1lib is not lib and n_c1 == 0 and not ("C1" in ABLATE or kc < 0):
        VIEW_STATS["c1_stage2"] = VIEW_STATS.get("c1_stage2", 0) + 1
        for key, cs in [(k, cs) for k, cs in lib if k in STRUCT_KEYS]:
            z = S7.predictor(cs)

            def leaves_of(P, n, z=z):
                zs = [_safe(z, p) for p in P]
                if any(v is None for v in zs[:n]):
                    return None
                return [("u", tuple(P)), ("r", tuple(zs))]
            cls, c = vs_fragment(obs, leaves_of, kc, 150000,
                                 lambda t, s, key=key, cs=cs: {"form": "C1", "concept_family": key, "concept": cs, "t": X._r(t), "size": s},
                                 U, lambda t: t not in ("u", "x"))
            out += cls; cut |= c
    t0 = _tick("t_c1", t0)
    lazy_skip = BIDIR.get("rival_need") and len({repr(v) for _, v in out}) >= 2   # AR46: the preimage search runs
    if lazy_skip:                                          # only when verification would otherwise have no rival
        VIEW_STATS["bidir_skipped"] = VIEW_STATS.get("bidir_skipped", 0) + 1
    if BIDIR["on"] and not lazy_skip and not (BIDIR.get("only_if_empty") and out):    # AR38 / AR39 P1
        for sp, vals in bidir_candidates(obs, U):   # added only if no L2 class predicts the same on U
            if not any(sp["t"] == s2["t"] or v2 == vals for s2, v2 in l2cls):
                out.append((sp, vals)); STATS["bidir_added"] = STATS.get("bidir_added", 0) + 1
    _tick("t_bidir", t0)
    return out, cut


def _lc_ops(t, acc):
    if isinstance(t, tuple):
        if t[0].startswith("lib:"):
            acc.add(t[0])
        for a in t[1:]:
            _lc_ops(a, acc)
    return acc


def lc_candidates(obs, lib, U):
    """AR10 C: the exact L2 fragment over the base operations plus every acquired law as a unary operation (size <= LC_K);
    only terms that use an acquired operation (the others are the L2 fragment's)."""
    if not lib:
        return [], False
    t0 = time.process_time()
    lib = lib_view(obs, U, lib)
    t0 = _tick("t_view", t0)
    try:
        return _lc_staged(obs, lib, U)
    finally:
        _tick("t_lc", t0)


def _lc_staged(obs, lib, U):
    if LIB_STAGE and ARCHIVE_KEYS:                    # AR45: active structures first; the archive only if they find nothing
        act = [(k, cs) for k, cs in lib if ("lib:" + k if not k.startswith("lib:") else k) not in ARCHIVE_KEYS]
        if len(act) < len(lib):
            cls, cut = _lc(obs, act, U)
            VIEW_STATS["lc_stage1"] = VIEW_STATS.get("lc_stage1", 0) + 1
            if cls:
                return cls, cut
            VIEW_STATS["lc_stage2"] = VIEW_STATS.get("lc_stage2", 0) + 1
    return _lc(obs, lib, U)


def _lc(obs, lib, U):
    specs = {"lib:" + k: cs for k, cs in lib}
    U0, st, ls = loop2.UNARY, X.STREAMS, X.LISTS
    loop2.UNARY = dict(U0)
    for name, cs in specs.items():
        loop2.UNARY[name] = S7.lc_op(S7.predictor(cs))
    X.STREAMS = X.LISTS = None                       # the shared enumeration caches are keyed without the operation set
    try:
        cls, cut = vs_fragment(obs, lambda P, n: [("x", tuple(P))], LC_K, 150000,
                               lambda t, s: {"form": "LC", "t": X._r(t), "size": s,
                                             "ops": {k: specs[k] for k in sorted(_lc_ops(t, set()))}},
                               U, lambda t: bool(_lc_ops(t, set())))
    finally:
        loop2.UNARY, X.STREAMS, X.LISTS = U0, st, ls
    STATS["lc_classes"] = STATS.get("lc_classes", 0) + len(cls)
    return cls, cut


# ---------------------------------------------------------------- search fragments (one collecting pass)
def _tr(*e):
    if TRACE and K11.LEVELLOG is not None:
        K11.LEVELLOG.append(list(e))


def search_candidates(obs, dom, lib, stats, consts, c2_fit, deadline, only=None, bound=None, best=None):
    _tr("PASS", -1, False, 0.0, True, False, 0)
    K11.COLLECT, K11.SKIP, K11.DEADLINE = [], {"L2", "C1"} | (ABLATE & {"L1", "L3", "L4r", "L4x"}), deadline
    K11.CHAIN_GATE = bound if (CHAIN_GATE or GATE_ALL) else None
    K11.GATE_ALL = GATE_ALL
    K11.CHAIN_VIRTUAL = S7.predictor(best) if (CHAIN_VIRTUAL and best is not None) else None
    K11.ONLY = None if only is None else {f for f in only if f not in ("C2", "K")}
    try:
        if only is None or K11.ONLY:
            K12.stage1(obs, dom, lib, stats, "L")
        cands = list(K11.COLLECT)
        cut = K11.DEADLINE_HIT[0]
        if K11.CHAIN_VIRTUAL is not None:
            VKEYS.update(_key(sp) for sp in cands if sp["form"] in ("L3", "L4r"))
    finally:
        K11.COLLECT, K11.SKIP, K11.DEADLINE, K11.ONLY, K11.CHAIN_GATE = None, set(), None, None, None
        K11.GATE_ALL = False
        K11.CHAIN_VIRTUAL = None
        K11.DEADLINE_HIT[0] = False
    if GATE_ALL and bound is not None:                 # shortest explanation in hand, including the laws just collected
        GATE[0] = min([bound] + [S7.LT(sp, max(2, len(lib))) for sp in cands])
    else:
        GATE[0] = None
    Z.K_BOUND = GATE[0]
    if time.process_time() < deadline:
        c2_gated = GATE[0] is not None and _c2_lower_bound() >= GATE[0]
        K11.GATED[0] += c2_gated and dom == "rel"
        if dom == "rel" and c2_fit is not None and "C2" not in ABLATE and (only is None or "C2" in only) and not c2_gated:
            tc = time.process_time()
            if ABSENCE_CERT and _certified("C2"):
                sp = None; STATS["cert_skips"] = STATS.get("cert_skips", 0) + 1
            else:
                c0 = X.CAP_HITS[0]
                sp = c2_fit(obs, stats)
                if ABSENCE_CERT and sp is None and X.CAP_HITS[0] == c0 and stats.get("c2_iters", E8.MAXIT) < E8.MAXIT - 1:
                    CERTS["C2"] = GATE[0] if GATE[0] is not None else float("inf")
            _tr("C2", -1, sp is not None, round(time.process_time() - tc, 4), True, False, 0)
            if sp is not None:
                cands.append(sp)
        want_k = "K" not in ABLATE and (only is None or "K" in only) and not (LAZY_K and (cands or STATS.get("exact_found")))
        if want_k and GATE[0] is not None and Z.k_lower_bound() >= GATE[0]:
            want_k = False; K11.GATED[0] += 1           # no K law can be shorter: no constants are invented
        if not want_k and LAZY_K and "K" not in ABLATE and (only is None or "K" in only):
            STATS["k_waiting"] = True                  # K was kept waiting by other laws
        tc = time.process_time()
        if want_k and ABSENCE_CERT and _certified("K"):
            want_k = False; STATS["cert_skips"] = STATS.get("cert_skips", 0) + 1
        c0 = X.CAP_HITS[0]
        sp = Z.fit_K(obs, _consts(consts), human=False) if want_k else None
        if ABSENCE_CERT and want_k and sp is None and X.CAP_HITS[0] == c0:
            CERTS["K"] = GATE[0] if GATE[0] is not None else float("inf")
        if want_k:
            _tr("K", -1, sp is not None, round(time.process_time() - tc, 4), True, False, 0)
        if sp is not None:
            cands.append(sp)
    else:
        cut = True
    return cands, cut


def _c2_lower_bound():
    """shortest possible C2 law: one one-node axiom and the term r"""
    return S7.TAG + 2 * S7.tbits("x")


def _bound(specs, nl):
    """AR8 C: description length of the shortest explanation in hand (None = nothing explains yet)"""
    return min((S7.LT(sp, nl) for sp in specs), default=None)


def _certified(fam):
    """AR14 A: the procedure returned nothing on this task's fit set with a complete enumeration (no cap, CEGIS ended
    without growth) under a bound >= the current one; observations only grow inside a task, so it returns nothing now"""
    c = CERTS.get(fam)
    if c is None:
        return False
    now = GATE[0] if GATE[0] is not None else float("inf")
    return now <= c


def _key(sp):
    return json.dumps(sp, sort_keys=True, default=str)


def _untested_virtual(sp):
    return VIRTUAL_RANK and _key(sp) in VKEYS and _key(sp) not in VTESTED


def _rank(c):
    return (1 if _untested_virtual(c["spec"]) else 0, c["L"])


def _best(specs, nl):
    """AR8 C: the shortest explanation in hand (None = nothing explains yet); V8b: built on real labels or tested"""
    return min((sp for sp in specs if not _untested_virtual(sp)), key=lambda sp: S7.LT(sp, nl), default=None)


# ---------------------------------------------------------------- the task
def solve(*a, **k):
    """AR30: timing wrapper (cpu_solve; parts cpu_exact, cpu_search, cpu_vals inside)"""
    t = time.process_time()
    H, st, rec = _solve(*a, **k)
    rec["cpu_solve"] = round(time.process_time() - t, 4)
    rec["bidir"] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in STATS.items() if k.startswith("bidir")}   # AR38
    rec["cpu_consts_total"] = round(CONSTS_CPU[0], 4)
    rec["consts_limits"] = list(CONSTS_LIM)
    return H, st, rec


def _solve(obs, dom, lib, stats, consts, c2_fit, budget_left, m=M_POOL, cap=None, evidence=False, ask_phase=None):
    """returns (spec or None, status-key, record)"""
    STATS.clear()
    K11.GATED[0] = 0
    CUR_LD[0] = S7.LD(obs)                         # AR31: the data length bounds every acceptable law
    if TRACE:
        tc = time.process_time()
        fx = [x for x, _ in obs.fit]; fy = [y for _, y in obs.fit]
        best_cov = 0
        for t, s_, v in X.enum_terms([("x", tuple(fx))], lambda t, i: X.ev_x(t, fx[i]), 2):
            best_cov = max(best_cov, sum(a == b for a, b in zip(v, fy)))
        STATS["coverage2"] = (round(best_cov / max(1, len(fy)), 3), round(time.process_time() - tc, 4))
    VKEYS.clear(); VTESTED.clear()
    xs = [x for x, _ in obs.fit]
    U = pool(dom, xs, m)
    nl = max(2, len(lib))
    rec = {"pool": m}
    deadline = time.process_time() + DEADLINE_SHARE * budget_left
    t0 = time.process_time()
    if LC and LC_FIRST and lib:                    # AR11 B: acquired representation first; the base fragments only below it
        lc, lc_cut = lc_candidates(obs, lib, U)
        STATS["lc_first"] = 1
        if lc:
            ex, ex_cut = exact_candidates(obs, lib, U, bound=min(S7.LT(sp, max(2, len(lib))) for sp, _ in lc))
            ex = lc + ex; ex_cut |= lc_cut
        else:                                      # it explains nothing: back to the base order (complete)
            ex, ex_cut = exact_candidates(obs, lib, U)
            ex_cut |= lc_cut
    else:
        ex, ex_cut = exact_candidates(obs, lib, U)
        base = [c for c in ex if c[0].get("src") != "bidir"] if BIDIR.get("gate_fix") else ex
        if LC_FAIR and NEW_KEYS:                   # AR43 P1: candidates from revised / competing knowledge do not
            base = [c for c in base if not _uses_new(c[0])]   # take away the older composition path's turn
        if LC and not base:                        # nothing in the current representation explains: extend it
            lc, lc_cut = lc_candidates(obs, lib, U)    # AR39: decided on the base fragment, before bidirectional candidates
            ex += lc; ex_cut |= lc_cut
    STATS["exact_found"] = bool([c for c in ex if c[0].get("src") != "bidir"] if BIDIR.get("gate_fix") else ex)
    t1 = time.process_time()
    if LAZY_CHAIN and ask_phase:
        ask_phase("discover0")                      # search-evaluation queries denied (worker _phase_denied)
        se, se_cut = search_candidates(obs, dom, lib, stats, consts, c2_fit, deadline)
        ask_phase("discover")
        if not ex and not se:
            se, se_cut = search_candidates(obs, dom, lib, stats, consts, c2_fit, deadline)
            STATS["chain_needed"] = 1
    else:
        se, se_cut = search_candidates(obs, dom, lib, stats, consts, c2_fit, deadline, bound=_bound([sp for sp, _ in ex], nl),
                                      best=_best([sp for sp, _ in ex], nl))
    t2 = time.process_time()
    rec["cpu_exact"], rec["cpu_search"] = round(t1 - t0, 3), round(t2 - t1, 3)
    C = [{"spec": sp, "vals": vu, "exact": True} for sp, vu in ex]
    for sp in se:
        if E8.first_fail(sp, obs) is None:
            p = S7.predictor(sp)
            C.append({"spec": sp, "vals": {u: _safe(p, u) for u in U if u not in obs.known}, "exact": False})
    rec["cpu_vals"] = round(time.process_time() - t2, 4)
    ld = S7.LD(obs)
    for c in C:
        c["L"] = S7.LT(c["spec"], nl)
    C = sorted([c for c in C if c["L"] < ld], key=_rank if VIRTUAL_RANK else (lambda c: c["L"]))
    if EVIDENCE_ALL:                       # labels asked by the search after the exact fragments were built
        C = [c for c in C if evidence_conflict(c["spec"], obs) is None]
        if not C and LAZY_K and STATS.get("k_waiting") and EVIDENCE_K:
            # the laws that kept the K family waiting do not reproduce the evidence: nothing explains the task yet
            STATS["exact_found"] = False
            se2, c2 = search_candidates(obs, dom, lib, stats, consts, c2_fit, deadline, only={"K"})
            se_cut |= c2
            ld = S7.LD(obs)
            for sp in se2:
                if evidence_conflict(sp, obs) is None and S7.LT(sp, nl) < ld:
                    p = S7.predictor(sp)
                    C.append({"spec": sp, "vals": {u: _safe(p, u) for u in U if u not in obs.known}, "exact": False,
                              "L": S7.LT(sp, nl)})
            STATS["evidence_k"] = 1
    rec["candidates"] = len(C); rec["families"] = sorted({c["spec"]["form"] for c in C})
    extra = []                                                     # computed distinguishing inputs (scope extension)
    queries = 0
    B = None
    while True:
        open_pts = [u for u in U + extra if u not in obs.known]
        top = C if evidence else C[:32]
        split = next((u for u in open_pts if len({json.dumps(c["vals"].get(u), default=str) for c in top}) > 1), None)
        if split is None and len(C) > 1 and "PROOF" not in ABLATE:  # agree on P: same law, or prove it on a bounded domain
            if B is None:
                B = bounded(dom) + larger(dom, xs)
            H = C[0]; hp = S7.predictor(H["spec"])
            for c in C[1:]:
                if json.dumps(c["spec"], sort_keys=True, default=str) == json.dumps(H["spec"], sort_keys=True, default=str):
                    continue
                cp = S7.predictor(c["spec"])
                d = next((b for b in B if b not in obs.known and _safe(hp, b) != _safe(cp, b)), None)
                if d is not None and len(extra) < 16:
                    extra.append(d)
                    for cc in C:
                        cc["vals"][d] = _safe(S7.predictor(cc["spec"]), d)
                    STATS["scope_extension"] = STATS.get("scope_extension", 0) + 1
                    split = d
                    break
            else:
                rec["proven_eq_bounded"] = len(C) - 1          # equal on the bounded domain, not refuted on larger inputs
        if split is None and PROBES and C and len(C) >= 1 and STATS.get("probes", 0) < PROBES and \
                (cap is None or obs.queries < cap) and not (PROBE_UNTESTED and
                    json.dumps(C[0]["spec"], sort_keys=True, default=str) in STATS.get("tested", set())):
            # no rival separates the candidates on P: test the answer where observational equivalence is weakest
            if B is None:
                B = bounded(dom) + larger(dom, xs)
            far = [b for b in larger(dom, xs, k=32, seed=5) if b not in obs.known]
            if LOW_FIRST:
                lo = min(K13.scale(x) for x in xs)
                below = sorted((b for b in bounded(dom) if K13.scale(b) < lo and b not in obs.known),
                               key=lambda b: (K13.scale(b), repr(b)))
                far = below + far
            if SEMANTIC:                                            # test only where the answer is executable
                hp0 = S7.predictor(C[0]["spec"])
                far = [b for b in far if _safe(hp0, b) is not None]
            if far:
                d = far[0]
                for cc in C:
                    cc["vals"][d] = _safe(S7.predictor(cc["spec"]), d)
                STATS["probes"] = STATS.get("probes", 0) + 1
                split = d
        if split is None:
            break
        if cap is not None and obs.queries >= cap:
            break
        if ask_phase:
            ask_phase("verify")
        y = obs.y(split)
        if y is None and split not in obs.known:                   # denied
            break
        if y is None and STATS.get("probes") and split not in U + extra:     # undefined target: no information
            obs.known[split] = None
            continue
        if SEMANTIC and (y is None or C15._big(y)):                # not evidence: no candidate can be tested here
            STATS["non_evidence"] = STATS.get("non_evidence", 0) + 1
            continue
        if not (EVIDENCE_ALL and (split, y) in obs.all):
            obs.all.append((split, y))
        queries += 1
        hkey = json.dumps(C[0]["spec"], sort_keys=True, default=str) if C else None
        refuted_fams = {family(c["spec"]) for c in C if not c["exact"] and c["vals"].get(split) != y}
        refuted_search = bool(refuted_fams)
        refuted_any = any(c["vals"].get(split) != y for c in C)
        C = [c for c in C if c["vals"].get(split) == y]
        if VIRTUAL_RANK and refuted_any:                   # a discriminating real label: the survivors are tested by it
            VTESTED.update(_key(c["spec"]) for c in C)
            C.sort(key=_rank)
        if hkey and any(json.dumps(c["spec"], sort_keys=True, default=str) == hkey for c in C):
            STATS.setdefault("tested", set()).add(hkey)
        if C and refuted_search and not NO_RESEARCH and time.process_time() < t0 + budget_left * 0.8:
            # a search family lost its law: only the search fragments look again (the exact classes just filter)
            have = {json.dumps(c["spec"], sort_keys=True, default=str) for c in C}
            if LAZY_CHAIN and ask_phase:
                ask_phase("discover0")                 # something still explains: no new chain labels
            se, c2 = search_candidates(obs, dom, lib, stats, consts, c2_fit,
                                       time.process_time() + DEADLINE_SHARE * max(0.0, budget_left - (time.process_time() - t0)),
                                       only=refuted_fams if TARGETED else None, bound=_bound([c["spec"] for c in C], nl),
                                       best=_best([c["spec"] for c in C], nl))
            se_cut |= c2
            if LAZY_CHAIN and ask_phase:
                ask_phase("verify")
            ld = S7.LD(obs)
            for sp in se:
                k = json.dumps(sp, sort_keys=True, default=str)
                if k not in have and E8.first_fail(sp, obs) is None and S7.LT(sp, nl) < ld:
                    p = S7.predictor(sp)
                    C.append({"spec": sp, "vals": {u: _safe(p, u) for u in U + extra if u not in obs.known}, "exact": False,
                              "L": S7.LT(sp, nl)})
            C.sort(key=_rank if VIRTUAL_RANK else (lambda c: c["L"]))
            STATS["research"] = STATS.get("research", 0) + 1
        if not C:                                                  # everything refuted: discover again from the new labels
            ex, c1 = exact_candidates(obs, lib, U)
            if LC and not ex:
                lc, lc_cut = lc_candidates(obs, lib, U)
                ex += lc; c1 |= lc_cut
            STATS["exact_found"] = bool(ex)
            se, c2 = search_candidates(obs, dom, lib, stats, consts, c2_fit, time.process_time() + DEADLINE_SHARE * max(0.0, budget_left - (time.process_time() - t0)),
                                       bound=_bound([sp for sp, _ in ex], nl), best=_best([sp for sp, _ in ex], nl))
            ex_cut |= c1; se_cut |= c2
            C = [{"spec": sp, "vals": vu, "exact": True} for sp, vu in ex]
            for sp in se:
                if E8.first_fail(sp, obs) is None:
                    p = S7.predictor(sp)
                    C.append({"spec": sp, "vals": {u: _safe(p, u) for u in U + extra if u not in obs.known}, "exact": False})
            ld = S7.LD(obs)
            for c in C:
                c["L"] = S7.LT(c["spec"], nl)
            C = sorted([c for c in C if c["L"] < ld], key=_rank if VIRTUAL_RANK else (lambda c: c["L"]))
            STATS["rediscover"] = STATS.get("rediscover", 0) + 1
    if EVIDENCE_ALL:                       # invariant on every return path: the law reproduces every valid observation
        n0 = len(C)
        C = [c for c in C if evidence_conflict(c["spec"], obs) is None]
        rec["evidence_dropped"] = n0 - len(C)
    rec.update(queries_verify=queries, scope_extension=STATS.get("scope_extension", 0), rediscover=STATS.get("rediscover", 0),
               research=STATS.get("research", 0), probes=STATS.get("probes", 0), chain_gated=K11.GATED[0],
               virtual_laws=len(VKEYS), virtual_tested=len(VKEYS & VTESTED),
               trace=(list(K11.LEVELLOG or []) if TRACE else None), coverage2=STATS.get("coverage2"), lc_classes=STATS.get("lc_classes", 0), lc_first=STATS.get("lc_first", 0), cert_skips=STATS.get("cert_skips", 0),
               vs_regrow=STATS.get("vs_regrow", 0), classes_left=len(C), exact_cut=ex_cut, search_cut=se_cut)
    if not C:
        rec["state"] = "UNSOLVED"
        return None, "unsolved", rec
    open_pts = [u for u in U + extra if u not in obs.known]
    unresolved = any(len({json.dumps(c["vals"].get(u), default=str) for c in C}) > 1 for u in open_pts)
    H = C[0]["spec"]
    rec["tested"] = json.dumps(H, sort_keys=True, default=str) in STATS.get("tested", set())
    rec["non_evidence"] = STATS.get("non_evidence", 0)
    if SINGLE_RULE and not unresolved and not rec["tested"]:
        rec["state"] = "HYPOTHESIS(untested)"
        return H, "hypothesis", rec
    if unresolved and ABSTAIN_TIE:                 # AR46: with no label left to tell them apart, the answer needs a reason;
        Ls = [S7.LT(c["spec"], nl) for c in C]      # the declared one is shorter description. A tie in length between
        diff = [i for i in range(1, len(C)) if any(json.dumps(C[i]["vals"].get(u), default=str) !=   # disagreeing laws
                                                    json.dumps(C[0]["vals"].get(u), default=str) for u in open_pts)]
        if diff and min(Ls[i] for i in diff) <= Ls[0]:  # (or a shorter rival) leaves no justified choice: abstain
            rec["state"] = "ABSTAIN"; rec["abstain"] = {"rivals": len(diff), "L0": round(Ls[0], 3), "Lmin_rival": round(min(Ls[i] for i in diff), 3)}
            return H, "unresolved", rec              # the answer is withheld; the law is kept as a hypothesis (knowledge)
    if unresolved:
        rec["state"] = "UNKNOWN"
        return H, ("unresolved" if evidence else "verified"), rec
    if ex_cut or se_cut:
        rec["state"] = "HYPOTHESIS"
        return H, ("hypothesis" if evidence else "verified"), rec
    rec["state"] = "VERIFIED(P)"
    rec["equivalence"] = "PROVEN-EQ(bounded) among surviving laws" if rec.get("proven_eq_bounded") else "OBS-EQ(P)"
    return H, "verified", rec


# ---------------------------------------------------------------- revision in the same space (step C)
NALT = 64
LC_FAIR = False      # AR43 P1
LIB_DEDUP = False    # AR45: one representative per observationally equal function (on the probe set) in the search view
C1_STAGE = False     # AR45c: two stages for the C1 fragment (structure-only entries second)
STRUCT_KEYS = set()
LIB_STAGE = False    # AR45: LC over the active view first; archived structures join only if that finds nothing
ARCHIVE_KEYS = set() # AR45: library keys of structure-only (archived) entries (set by the worker)
VIEW_STATS = {}
CUR_DOM = None
ABSTAIN_TIE = False  # AR46: abstain when disagreeing surviving laws are not shorter-first ordered
MEMO = False         # AR46: reuse results that depend only on unchanged inputs (within one task session)
_BIDIR_MEMO = {}
_VIEW_MEMO = {}
NEW_KEYS = set()     # library keys of knowledge produced by revision (set by the worker)


def _uses_new(sp):
    t = json.dumps(sp, default=str)
    return any(f'"{k}"' in t for k in NEW_KEYS)


def maintain(obs, dom, lib, evidence_of, H, budget_left, m=M_POOL):
    """AR40: knowledge maintenance separated from the path that solved the task. The task already has a verified law H
    (here: one that uses no memory). The evidence about memory is the same as in revise - the task's observed labels,
    read through a short relation C1(u, r = memory(x)); no query is spent and predictions are not used as labels. A memory G is revised only if (1) no relation over G itself reproduces the labels and
    (2) an alternative G2, consistent with G's own evidence, does. The task's law is then re-expressed as C1 over G2,
    equal to H on every observed point and on the pool. Otherwise nothing changes (insufficient ground = no revision)."""
    t0 = time.process_time()
    hp = S7.predictor(H)
    Uq = pool(dom, [x for x, _ in obs.fit], m)
    known = {}
    for x, y in obs.all:
        if y is not None:
            known.setdefault(x, y)
    Q = list(known)                                     # observed labels only: the verified law's predictions are not evidence
    ys = tuple(known[q] for q in Q)
    cur = list(dict.fromkeys(Q + Uq))
    info = {"memories_checked": 0, "consistent": 0, "alternatives_screened": 0, "observed_points": len(Q)}
    for key, G in lib:
        if time.process_time() - t0 > 0.5 * budget_left:
            info["budget_stop"] = True
            break
        EG = evidence_of(key)
        if not EG:
            continue
        info["memories_checked"] += 1
        gp = S7.predictor(G)
        zg = tuple(_safe(gp, q) for q in Q)
        if any(z is None for z in zg):
            continue
        if any(t not in ("u", "x") for t, s, v in
               X.matches([("u", tuple(Q)), ("r", zg)], lambda t, i: X.ev_xr(t, Q[i], zg[i]), 3, ys)):
            info["consistent"] += 1
            continue                                    # the memory relates to the task as it is: nothing to revise
        ex = list(dict.fromkeys(x for x, _ in EG)); lab = dict(EG); ey = tuple(lab[x] for x in ex)
        P = ex + [c for c in cur if c not in set(ex)]; n = len(ex)
        gv = [_safe(gp, c) for c in P[n:]]
        alts = [{"form": "L2", "t": X._r(t), "size": s}
                for t, s, v in X.matches([("x", tuple(P))], lambda t, i: X.ev_x(t, P[i]), 4, ey) if list(v[n:]) != gv]
        alts = sorted(alts, key=lambda a: S7.LT(a, 2))[:NALT]
        info["alternatives_screened"] += len(alts)
        for G2 in alts:
            p2 = S7.predictor(G2)
            zs = tuple(_safe(p2, q) for q in Q)
            if any(z is None for z in zs):
                continue
            for t, s, v in X.matches([("u", tuple(Q)), ("r", zs)], lambda t, i: X.ev_xr(t, Q[i], zs[i]), 3, ys):
                if t in ("u", "x") or "'r'" not in repr(X._r(t)):
                    continue
                rk = "rev:" + key.split(":", 1)[-1]
                law = {"form": "C1", "concept_family": rk, "concept": G2, "t": X._r(t), "size": s}
                lp = S7.predictor(law)
                if any(_safe(lp, u) != _safe(hp, u) for u in Uq):
                    info["rejected_disagrees_with_solution"] = info.get("rejected_disagrees_with_solution", 0) + 1
                    continue                            # the revision would change the verified answer: no ground, no revision
                mG = max(K13.scale(x) for x in ex)
                D = [c for c in cur if _safe(gp, c) != _safe(p2, c)]
                kind = "error" if any(K13.scale(c) <= mG for c in D) else "scope"
                info.update(key=key, revises=key.split(":", 1)[-1], kind=kind, alternative=G2, disagreement_points=len(D),
                            evidence_scale=mG, inferred_from="observed task labels where the memory and the alternative differ",
                            cpu=round(time.process_time() - t0, 4))
                return law, info
    info["cpu"] = round(time.process_time() - t0, 4)
    return None, info


def revise(obs, dom, lib, evidence_of, stats, consts, c2_fit, budget_left, m=M_POOL, cap=None, evidence=False, ask_phase=None):
    """The task has no explanation. For each memory G with stored evidence: its alternatives are the classes of the same
    exact space consistent with G's own evidence, kept apart on the current task's points (P = G's evidence + task points
    + U). An alternative that makes the task explainable (C1 over it) is tried with the full solve; accepted only when the
    task law uses it and is verified. Kind: error if G and the alternative differ at a point within G's evidence scale,
    else scope (G stays right on its own scale)."""
    t0 = time.process_time()
    Uq = pool(dom, [x for x, _ in obs.fit], m)
    xs_task = list(dict.fromkeys(x for x, _ in obs.all))
    cur = list(dict.fromkeys(xs_task + Uq))
    tried = []
    for key, G in lib:
        EG = evidence_of(key)
        if not EG or time.process_time() - t0 > 0.8 * budget_left:
            continue
        ex = list(dict.fromkeys(x for x, _ in EG))
        lab = dict(EG)
        ey = tuple(lab[x] for x in ex)
        P = ex + [c for c in cur if c not in set(ex)]
        n = len(ex)
        gp = S7.predictor(G)
        gv = [_safe(gp, c) for c in P[n:]]
        alts = [{"form": "L2", "t": X._r(t), "size": s}
                for t, s, v in X.matches([("x", tuple(P))], lambda t, i: X.ev_x(t, P[i]), 4, ey) if list(v[n:]) != gv]
        alts = sorted(alts, key=lambda a: S7.LT(a, 2))[:NALT]
        Q = xs_task
        ys = tuple(obs.y(q) for q in Q)
        for G2 in alts:
            if time.process_time() - t0 > 0.8 * budget_left:
                break
            p2 = S7.predictor(G2)
            zs = tuple(_safe(p2, q) for q in Q)
            if any(z is None for z in zs):
                continue
            if not any(t not in ("u", "x") for t, s, v in
                       X.matches([("u", tuple(Q)), ("r", zs)], lambda t, i: X.ev_xr(t, Q[i], zs[i]), 3, ys)):
                continue
            tried.append(G2["t"])
            rk = "rev:" + key.split(":", 1)[-1]
            lib2 = [(k, v) for k, v in lib if k != key] + [(rk, G2)]
            H, st, rec = solve(obs, dom, lib2, stats, consts, c2_fit, budget_left - (time.process_time() - t0), m=m, cap=cap,
                               evidence=evidence, ask_phase=ask_phase)
            if H is not None and st == "verified" and f'"{rk}"' in json.dumps(H, default=str):
                mG = max(K13.scale(x) for x in ex)
                D = [c for c in cur if _safe(gp, c) != _safe(p2, c)]
                kind = "error" if any(K13.scale(c) <= mG for c in D) else "scope"
                return H, {"key": key, "revises": key.split(":", 1)[-1], "kind": kind, "alternative": G2, "disagreement_points": len(D),
                           "evidence_scale": mG, "alternatives_screened": len(alts), "alternatives_tried": len(tried),
                           "inferred_from": "task labels at points where the memory and the alternative differ"}, rec
    return None, {"alternatives_tried": len(tried)}, None
