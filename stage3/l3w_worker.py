"""NEUMANN unified discovery worker (SR9, contract results/L3/L3_SR9_CONTRACT.md). One process, line JSON on
stdin/stdout, superset of the Codex external discovery protocol:
  {"kind":"relation-c2","public":{"fit":[[x,y]..],"all":[[x,y]..]}}                -> ["result", {...}]
  {"kind":"law-session","public":{"domain":d,"tasks":[{"id":..,"fit":[[x,y]..]}],"library":[{"id","spec"}]}}
      worker -> ["observe", id, x]   host -> y | null        ...   worker -> ["result", {...}]
The worker sees public observations only: reference functions and task generators of the suite are replaced by an
object that raises, and an audit hook denies reads outside the standard library and the engine sources, all writes,
sockets and subprocesses (Python-level boundary, not OS isolation).
Usage: python3 -B l3w_worker.py MODE   (MODE = W: SR8 engine; WG: SR8 engine + goal-directed C2)"""
import json, math, os, signal, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, HERE)
import loop2, loop3, loop3_suite as S, l3_learn as L                       # noqa: E402
import l3s5_axiom as X, l3s6_axiom as Z, l3s7_axiom as S7, l3s8_axiom as E8  # noqa: E402
import l3s11_axiom as K11, l3s12_axiom as K12, l3s13_axiom as K13         # noqa: E402  (before the boundary)
import l3s13_scope as SC13, l3s14_axiom as C14, l3s15_axiom as C15         # noqa: E402

import l3s16_axiom as C16, l3s17_axiom as C17, l3s18_axiom as C18         # noqa: E402
import l3ar_axiom as AR                                                    # noqa: E402
import l3ar4_ss as SS                                                      # noqa: E402  (AR4 semantic space)

MODE = sys.argv[1] if len(sys.argv) > 1 else "W"
BASES = ("U0", "U1", "C", "D", "L", "W", "WG")
FLAGS = set()
while MODE not in BASES and MODE and MODE[-1] in "SXABRUFPNEVYQ":     # suffixes: S scope (SR13), X critique (SR14),
    FLAGS.add(MODE[-1]); MODE = MODE[:-1]                       # A adaptive (SR15), B standard-first, R random,
ADAPT, STD, RAND = "A" in FLAGS, "B" in FLAGS, "R" in FLAGS     # U shared state, F fit-only observations (SR16)
PRICED = "P" in FLAGS                                          # P one priced budget (SR17)
ENDS1, ENDS2 = "N" in FLAGS, "E" in FLAGS                     # N min end + analysis, E both ends + analysis (SR18)
RIVAL, REVISE = "V" in FLAGS, "Y" in FLAGS                     # AR1: V rival laws from the enumerator, Y premise revision
UNIFIED = "Q" in FLAGS                                         # AR2: one conditional search (discovery, verification, revision)
CRIT = "X" in FLAGS or ADAPT or STD or RAND or PRICED or ENDS1 or ENDS2 or RIVAL
BUDGET = None
SCOPE, SHARE, FITONLY = "S" in FLAGS, "U" in FLAGS, "F" in FLAGS
MAXRE = 3
FOREIGN = []                                # AR48: cross-domain source laws (empty unless an arm passes them)
OPTS = {}                                   # AR3: options from the request ("ar3": {...}); {} = AR2 behaviour
PHASE = ["discover"]                        # AR3: who asked a query (discover / rival / verify / revise)
QBY = {}
QUERY_CAP, TASK_CPU = None, None            # EVAL1 interface: per-task query cap and CPU budget (None = unlimited)
_DENIED = object()


class TaskBudget(BaseException):
    """BaseException: generic `except Exception` handlers inside the search must not swallow the budget signal"""


def _prof(*a):
    raise TaskBudget()


def supported(dom, v):
    """EVAL1 interface: does a value belong to the domain's input/output type? (no conversion is ever attempted)"""
    if dom == "nat":
        return isinstance(v, int) and not isinstance(v, bool) and v >= 0
    if dom == "list":
        return isinstance(v, tuple) and all(isinstance(a, int) and not isinstance(a, bool) for a in v)
    if dom == "rel":
        return (isinstance(v, tuple) and len(v) == 2 and all(isinstance(a, int) and not isinstance(a, bool) for a in v)
                and v[0] >= 1 and 0 <= v[1] < (1 << (v[0] * v[0])))
    return False


if SHARE:                                  # SR16 exact shared computation state
    X.COMPOSE = True; X.A.SHARE = True; Z.FIXMEMO = {}


class Closed:
    def _no(self, *a, **k):
        raise PermissionError("closed discovery boundary: task truth is held by the host")
    __getattr__ = __getitem__ = __call__ = __iter__ = __contains__ = __len__ = _no


S.FAMILIES = Closed()
S.make_task = Closed()
DENIED = []
STDLIB = os.path.realpath(os.path.dirname(os.__file__))


def _hook(event, args):
    if event == "open":
        path, mode, flags = args
        if isinstance(path, int):
            return
        p = os.path.realpath(os.fsdecode(path))
        write = isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)
        if not write and (p.startswith(STDLIB) or (p.startswith(HERE + os.sep) and p.endswith(".py")
                                                    and os.path.dirname(p) == HERE)):
            return
    elif not event.startswith(("socket.", "subprocess.", "os.exec", "os.spawn", "os.system", "os.remove",
                               "os.rename", "os.mkdir", "os.rmdir", "os.symlink", "os.link", "ctypes.")):
        return
    DENIED.append(event)
    raise PermissionError(f"closed discovery boundary: {event}")


def dec(v):
    return tuple(dec(a) for a in v) if isinstance(v, list) else v


def enc(v):
    return [enc(a) for a in v] if isinstance(v, tuple) else v


def send(msg):
    sys.stdout.write(json.dumps(msg, separators=(",", ":"), default=str) + "\n"); sys.stdout.flush()


class ObsW:
    """the same observation set as l3s6_axiom.ObsB, built from public data; labels for new points come from the host"""
    def __init__(self, dom, tid, fit, ask):
        self.tid, self.ask = tid, ask
        self.fit = [(dec(x), dec(y)) for x, y in fit]
        self.known = dict(self.fit)
        self.queries = 0
        self.all = list(self.fit)
        self.denied = 0
        for x in ([] if FITONLY else L.af_inputs(dom)):
            v = self._get(x)
            if v is _DENIED:
                continue
            self.all.append((x, v))
        self.boundary, self.excluded = [], []
        pts, _ = Z.boundary_points([x for x, _ in self.all])
        if FITONLY:
            pts = []                                            # SR16 C: the 48 fit points are the only observations
        have = {x for x, _ in self.all}
        for b in pts:
            if b in have:
                continue
            y = self._get(b)
            if y is _DENIED:
                continue
            if y is None:
                self.excluded.append(b); continue
            self.boundary.append(b); self.all.append((b, y))
        self.scope = None
        if SCOPE:
            pts, self.scope = K13.frontier(dom, [x for x, _ in self.all])
            have = {x for x, _ in self.all}
            used = 0
            for p in pts:
                if p in have:
                    continue
                y = self._get(p)
                if y is None or y is _DENIED:
                    continue
                self.all.append((p, y)); used += 1
            self.scope["frontier_points_used"] = used
        self._ready = True

    def _justified(self, v):
        """AR25 C (strict arm only): the justified domain = the sizes in the task's given fit"""
        if not hasattr(self, "_J"):
            xs = [x for x, _ in self.fit]
            if xs and all(isinstance(x, tuple) and len(x) == 2 and isinstance(x[0], int) and isinstance(x[1], int) for x in xs):
                ns = {x[0] for x in xs}; self._J = lambda x: isinstance(x, tuple) and len(x) == 2 and x[0] in ns
            elif xs and all(isinstance(x, tuple) for x in xs):
                m = max(len(x) for x in xs); self._J = lambda x: isinstance(x, tuple) and len(x) <= m
            elif xs and all(isinstance(x, int) for x in xs):
                m = max(xs); self._J = lambda x: isinstance(x, int) and x <= m
            else:
                self._J = lambda x: True
        return self._J(v)

    def _get(self, v):
        if v not in self.known and OPTS.get("domain_strict") and not self._justified(v):
            self.denied += 1
            DOMAIN_DENIED[0] += 1
            return _DENIED                        # AR25 C strict: no evidence outside the justified domain
        if v not in self.known:
            if (QUERY_CAP is not None and self.queries >= QUERY_CAP) or _phase_denied():
                self.denied += 1
                return _DENIED                    # not asked, not cached: the label stays unknown
            self.queries += 1
            QBY[PHASE[0]] = QBY.get(PHASE[0], 0) + 1
            self.known[v] = self.ask(self.tid, v)
            a = self.known[v]
            if OPTS.get("evidence_all") and getattr(self, "_ready", False) and a is not None and not C15._big(a):
                self.all.append((v, a))           # AR7 P0: every valid answer is evidence, whoever asked for it
        return self.known[v]

    def y(self, v):
        r = self._get(v)
        return None if r is _DENIED else r


DOMAIN_DENIED = [0]


def _phase_denied():
    """AR3 d: D-A denies search-evaluation queries in fit-only discovery and in the rival search; D-Rr keeps r queries
    for verification (distinguishing points) only"""
    if OPTS.get("adaptive") and PHASE[0] in ("discover0", "rival"):
        return True
    if OPTS.get("lazy_chain") and PHASE[0] == "discover0":
        return True
    rv = OPTS.get("reserve")
    if rv and PHASE[0] not in ("verify", "invent") and QUERY_CAP is not None and sum(v for k, v in QBY.items() if k != "verify") >= QUERY_CAP - rv:
        return True
    iv = OPTS.get("invent_reserve")                  # AR47: the same cap; the last iv queries are kept for invention
    if iv and PHASE[0] != "invent" and QUERY_CAP is not None and sum(QBY.values()) >= QUERY_CAP - iv:
        return True
    return False


def _cuts(obs):
    """AR3 c: enumeration caps, CEGIS / guard cuts and denied queries so far (a search with a change is incomplete)"""
    return (X.CAP_HITS[0], E8.CUT[0], getattr(obs, "denied", 0))


# ---------------------------------------------------------------- goal-directed C2 (mode WG)
C2FAIL = None
_LBITS = {}             # AR8 D: description bits of a C2 axiom set (task independent)


def fit_c2_goal(obs, stats):
    """C2 on a small point set Q: start from the examples the target changes most (Codex order), grow Q by
    counterexamples (SR8). Same law language and caps as l3s5_axiom.invent_concepts / fit_concept."""
    rows = sorted(obs.fit, key=lambda r: -((r[0][1] ^ r[1][1]).bit_count() if r[0][0] == r[1][0] else 0))
    Q = []
    for x, _ in rows:
        if x not in Q:
            Q.append(x)
        if len(Q) == 4:
            break
    T = [(t, s) for t, s in X.A.terms(2) if -1 not in X.A.polarity(t)]
    base = [(t, s) for t, s in T if "y" not in repr(t)]
    cands = [((b,), sb) for b, sb in base] + [((b, r), sb + sr) for (b, sb) in base for (r, sr) in T if r != b]
    cands.sort(key=lambda z: z[1])
    cands = cands[:40000]
    gate = SS.GATE[0] if OPTS.get("gate_all") else None   # AR8 D (D8G): only C2 laws shorter than the explanation in hand
    room = {}
    if gate is not None:
        nb = S7.tbits("x")
        for laws, _ in cands:
            lb = _LBITS.get(laws)
            if lb is None:
                lb = _LBITS[laws] = sum(S7.tbits(l) for l in laws)
            r = gate - S7.TAG - lb
            if r > nb:
                room[laws] = min(3, int(r / nb - 1e-9) - 1)
        cands = [c for c in cands if c[0] in room]
    fail = C2FAIL                                    # AR6: concepts proven useless on a subset of Q (monotone), or None
    for it in range(E8.MAXIT):
        ys = [obs.y(q) for q in Q]
        seen, grown = set(), False
        Qs = set(Q)
        for laws, _ in cands:
            if fail is not None:
                f = fail.get(laws)
                if f is not None and f <= Qs:
                    continue
            beh = tuple(X.A.least_model(list(laws), q) for q in Q)
            if any(v is None for v in beh):
                if fail is not None:
                    fail[laws] = frozenset(Q)
                continue
            if beh in seen:
                continue
            seen.add(beh)
            leaves = [("u", tuple(Q)), ("r", beh)]
            hit, cap0 = False, X.CAP_HITS[0]
            for t, s, v in X.matches(leaves, lambda t, i: X.ev_xr(t, Q[i], beh[i]), room.get(laws, 3) if gate is not None else 3,
                                     ys, cap=60000):
                hit = True
                if True:
                    spec = {"form": "C2", "laws": [repr(l) for l in laws], "t": X._r(t), "size": s}
                    cx = E8.first_fail(spec, obs)
                    if cx is None and S7.excluded(spec):        # AR2: fits but not the objective -> keep scanning
                        continue
                    if cx is None:
                        stats.update(c2_iters=it, c2_Q=len(Q), c2_concepts=len(seen)); return spec
                    if cx not in Q:
                        Q.append(cx); grown = True
                    break
            if not hit and fail is not None and X.CAP_HITS[0] == cap0:
                fail[laws] = frozenset(Q)            # no term of the fragment gives ys on Q: none can on any Q' >= Q
            if grown:
                break
        if not grown:
            break
    stats.update(c2_iters=it, c2_Q=len(Q)); return None


def later_stages(dom, fams, solved, res, O, accept_fn, inv_log, seed):
    """SR7 later stages without R (identical to l3s7_axiom.later_stages with prog=False), C2 replaceable"""
    def stage(name, fn):
        for fam in fams:
            if fam in solved:
                continue
            r = res[fam]
            t0 = time.process_time(); obs = O(fam); q0 = obs.queries
            try:
                spec = fn(fam, obs, r)
            except MemoryError:
                spec = None
            r["cpu"] = round(r["cpu"] + time.process_time() - t0, 2); r["queries"] += obs.queries - q0
            if spec is not None and accept_fn(obs)(spec):
                solved[fam] = spec; r.update(spec=spec, L_T=round(S7.LT(spec, len(solved)), 1), stage=name, status=None)

    def c1(fam, obs, r):
        return X.fit_concept(obs, [(f2, s2) for f2, s2 in solved.items() if s2["form"] in ("L1", "L2", "L3", "L4x", "L4r", "C1", "C2")])

    def c1_fix():
        n = -1
        while n != len(solved):
            n = len(solved); stage("C1", c1)

    c1_fix()
    if dom == "rel":
        if MODE == "WG":
            stage("C2", lambda fam, obs, r: fit_c2_goal(obs, r.setdefault("cegis", {})))
        else:
            stage("C2", lambda fam, obs, r: X.fit_concept(obs, X.invent_concepts(obs), invented_laws=True))
    o0 = O(fams[0])
    consts, _ = Z.invent_constants([x for x, _ in o0.all], len(o0.boundary))
    inv_log[seed] = {"constants": [[repr(t), v, s] for t, v, s in consts]}
    stage("K", lambda fam, obs, r: Z.fit_K(obs, consts, human=False))
    c1_fix()


def session(dom, tasks, library, ask):
    """the body of l3s8_axiom.run for one (domain, seed) session, on public tasks"""
    if OPTS.get("ripple_recursive") is not None or OPTS.get("domain_guard"):
        AR.RIPPLE_RECURSIVE = bool(OPTS.get("ripple_recursive"))
    AR.RIPPLE_KEEP_UNDETERMINED = bool(OPTS.get("ripple_keep_undetermined"))   # AR40b
    AR.RIPPLE_KEEP_SUPPORTED = bool(OPTS.get("ripple_keep_supported"))         # AR40c
    AR.COUNT_CYCLES = bool(OPTS.get("know42"))                                  # AR42
    AR.KEEP_STRUCTURES = bool(OPTS.get("keep_structures"))                      # AR42b
    AR.COEXIST = bool(OPTS.get("coexist"))                                       # AR43 P0
    AR.OPEN_CLAIMS = bool(OPTS.get("open_claims"))                               # AR46
    SS.LC_FAIR = bool(OPTS.get("lc_fair"))                                       # AR43 P1
    if OPTS.get("domain_guard"):                       # AR15 fix: an unknown semantics ends as UNSUPPORTED, not KeyError
        try:
            loop3.set_dom(dom)
        except KeyError:
            return {t["id"]: dict(_unsup_rec(), status="UNSUPPORTED(domain)") for t in tasks}, [], {}
    loop3.set_dom(dom)
    unsup = {t["id"] for t in tasks if not t["fit"] or not all(supported(dom, dec(x)) and supported(dom, dec(y)) for x, y in t["fit"])}
    tasks = [t for t in tasks if t["id"] not in unsup]
    ingest_log = []
    RESOLVED_OUT.clear()
    if OPTS.get("reuse_presolve") and OPTS.get("share_obs") and library:   # AR45b: an observation the system already
        library = _resolve_contests(dom, library, ask, tasks, budget=0, any_relevance=True)   # has decides any contest first
    if OPTS.get("target_query") and OPTS.get("target_mode", "during") == "during" and library:   # AR43 P0
        library = _resolve_contests(dom, library, ask, tasks)
    if REVISE and library:
        library, ingest_log = AR.ingest(library)
        LIB_UNITS.clear(); LIB_UNITS.update({f"lib:{e['id']}": e["unit"] for e in library if e.get("unit")})
    SS.CUR_DOM = dom                                   # AR45: library search view
    SS.LIB_DEDUP, SS.LIB_STAGE = bool(OPTS.get("lib_dedup")), bool(OPTS.get("lib_stage"))
    SS.C1_STAGE = bool(OPTS.get("c1_stage"))                                     # AR45c
    SS.MEMO = bool(OPTS.get("memo"))                                             # AR46
    SS.ABSTAIN_TIE = bool(OPTS.get("abstain_tie"))
    SS.STRUCT_KEYS.clear()
    SS.STRUCT_KEYS.update(f"lib:{e['id']}" for e in library if (e.get("unit") or {}).get("structure_only")
                          or (e.get("unit") or {}).get("claim_status") == "open")   # AR46: an open claim's structure is refuted
    SS.ARCHIVE_KEYS.clear(); SS.VIEW_STATS.clear()
    if SS.LIB_STAGE:                                   # archived structures, and (AR45) unresolved competitors with the
        rev_ids = {e["id"] for e in library if (e.get("unit") or {}).get("claim_status") == "contested"
                   and (e.get("unit") or {}).get("revises")}             # laws relinked onto them: the second stage
        SS.ARCHIVE_KEYS.update(f"lib:{e['id']}" for e in library if (e.get("unit") or {}).get("structure_only")
                               or e["id"] in rev_ids
                               or (e["id"].endswith(".relink") and any(r in json.dumps(e.get("spec"), default=str) for r in rev_ids)))
    if OPTS.get("lc_fair"):                            # AR43 P1: which library keys are revision-derived knowledge
        SS.NEW_KEYS.clear()
        for e in library:
            if (e.get("unit") or {}).get("revises") or e["id"].endswith(".relink"):
                SS.NEW_KEYS.update({f"lib:{e['id']}", f"lib:lib:{e['id']}"})
    if not tasks:
        return {tid: _unsup_rec() for tid in unsup}, [], {}
    fams = [t["id"] for t in tasks]
    fit = {t["id"]: t["fit"] for t in tasks}
    STRUCT_KNOWN.clear(); STRUCT_OUT.clear()       # AR21: structure knowledge from the library (no recomputation)
    for e in library:
        if (e.get("spec") or {}).get("form") == "STRUCTURE":
            STRUCT_KNOWN[e["spec"]["dom"]] = e["spec"]
    if OPTS.get("bidir"):                          # AR38: acquired preimage laws as an L2 candidate generator
        SS.BIDIR.update(on=True, dom=dom, d_down=OPTS.get("bidir_down", 3), gate_fix=bool(OPTS.get("bidir_gate_fix")),
                        only_if_empty=bool(OPTS.get("bidir_only_if_empty")), rival_need=bool(OPTS.get("bidir_rival_need")))
    if OPTS.get("fact_memo"):                      # AR30
        import l3facts as _LF
        _LF.MEMO = True
    if OPTS.get("struct_registry"):                # AR29: every path (predictors, certification, construction) loads it
        import l3struct as _LS
        _LS.KNOWN = STRUCT_KNOWN
    solved = {f"lib:{e['id']}": S7._norm(e["spec"]) for e in library}     # SR15 fix: JSON lists -> tuple base values
    lib_keys = set(solved)
    res, cache, inv_log = {}, {}, {}

    def O(tid):
        if tid not in cache:
            cache[tid] = ObsW(dom, tid, fit[tid], ask)
        return cache[tid]

    def accept_fn(obs):
        ld = S7.LD(obs)
        return lambda spec: S7.LT(spec, len(solved)) < ld

    if UNIFIED:
        res, out_lib, inv_log = session_ar2(dom, fams, solved, lib_keys, res, O, inv_log)
        if OPTS.get("know42"):
            out_lib = _know42(out_lib, res, O, fit, library)
        if OPTS.get("target_query") and OPTS.get("target_mode") == "after":
            _resolve_after(dom, library, out_lib, res, ask, tasks, CAP0[0])
        out_lib = out_lib + list(RESOLVED_OUT)
        for r_ in res.values():
            r_["lib_view"] = dict(SS.VIEW_STATS) or None
        for r_ in res.values():
            r_["target_resolutions"] = [e["unit"] for e in RESOLVED_OUT] or None
        inv_log["ingest"] = ingest_log
        res.update({tid: _unsup_rec() for tid in unsup})
        for tid, r in res.items():
            if tid in cache:
                r["queries_denied_by_cap"] = cache[tid].denied
        return res, out_lib, inv_log
    if MODE in ("U0", "U1", "C", "D", "L"):
        res, out_lib, inv_log = session_ucs(dom, fams, solved, lib_keys, res, O, inv_log)
        if OPTS.get("know42"):
            out_lib = _know42(out_lib, res, O, fit, library)
        if OPTS.get("target_query") and OPTS.get("target_mode") == "after":
            _resolve_after(dom, library, out_lib, res, ask, tasks, CAP0[0])
        out_lib = out_lib + list(RESOLVED_OUT)
        for r_ in res.values():
            r_["lib_view"] = dict(SS.VIEW_STATS) or None
        for r_ in res.values():
            r_["target_resolutions"] = [e["unit"] for e in RESOLVED_OUT] or None
        inv_log["ingest"] = ingest_log
        res.update({tid: _unsup_rec() for tid in unsup})
        for tid, r in res.items():
            if tid in cache:
                r["queries_denied_by_cap"] = cache[tid].denied
        return res, out_lib, inv_log
    for tid in fams:
        t0 = time.process_time(); obs = O(tid); q0 = obs.queries; stats = {}
        spec, log, dyn = E8.stage1(obs, dom, "E", stats)
        c = round(time.process_time() - t0, 2)
        res[tid] = {"spec": spec, "L_T": round(S7.LT(spec), 1) if spec else None, "L_D": round(S7.LD(obs), 1),
                    "stage": "1", "status": None, "families": log, "cegis": stats,
                    "queries": obs.queries - q0, "cpu": c, "cpu_stage1": c}
        if spec is not None:
            solved[tid] = spec
    later_stages(dom, fams, solved, res, O, accept_fn, inv_log, "session")
    out_lib = [{"id": k, "spec": v} for k, v in solved.items() if k not in lib_keys]
    return res, out_lib, inv_log


STRATEGY = {}           # AR11 B: experience of the answers' representations {"L2"|"C1"|"LC"|"search": count} (domain)
STRATEGY_DELTA = {}




RESOLVED_OUT = []
CAP0 = [None]       # AR45: the task's query cap as given
TARGET_OBS = []     # AR44: [target tid, x, y] observations this run already made (relayed by the harness)


def _resolve_contests(dom, library, ask, tasks, budget=None, prefer=(), any_relevance=False):
    """AR43 P0 (option target_query): for each unresolved contest (an original claim and its error-revision competitors,
    l3know.contests), ask the TARGET task once at the first point where the hypotheses disagree (low inputs of the
    domain, then the candidates near the target's evidence). The hypotheses that give the observed label win; the others
    are refuted on their own target. Only contests whose hypotheses disagree on this task's own inputs are asked about
    (most such inputs first); at most OPTS target_query_max queries per session, taken from the query cap."""
    global QUERY_CAP
    import l3know as KN
    loop3.set_dom(dom)
    C = KN.contests(library)
    by = {e["id"]: e for e in library}
    after = budget is not None
    budget = min(OPTS.get("target_query_max", 2), QUERY_CAP or 0) if budget is None else budget
    added = []
    xs_task = [dec(x) for t in tasks for x, _ in t["fit"]]

    def relevance(o):                                  # expected information for THIS task: on how many of its inputs
        ps = [S7.predictor(S7._norm(h["spec"])) for h in [by[o]] + C[o][:KN.HYP_MAX - 1]]   # the hypotheses disagree
        return sum(len({repr(KN._safe(p, x)) for p in ps}) > 1 for x in xs_task)
    order = sorted((o for o in C if any_relevance or relevance(o) > 0),
                   key=lambda o: (o not in prefer, -relevance(o), o))           # AR45 after-mode: own revisions first
    for o in order:
        if len([e for e in added if not e["unit"].get("reused")]) >= budget and not OPTS.get("share_obs"):
            break
        hyps = [by[o]] + C[o][:KN.HYP_MAX - 1]
        ev = AR.evidence(by[o].get("unit"))
        cand = sorted(set(C15.low(dom)) | set(K13.candidates(dom, [x for x, _ in ev])), key=lambda x: (K13.scale(x), repr(x)))
        cand = [c for c in cand if c not in {x for x, _ in ev}]
        specs = [S7._norm(h["spec"]) for h in hyps]
        tgt = KN.base_target(o)
        seen = [(dec(a), dec(b)) for t_, a, b in (TARGET_OBS if OPTS.get("share_obs") else []) if t_ == tgt]
        x, vals = KN.distinguishing_point(specs, [a for a, _ in seen])   # AR44: an observation the system already has
        if x is not None:
            y = dict(seen)[x]; reused = True
        else:
            x, vals = KN.distinguishing_point(specs, cand)
            if x is None:
                continue
            if len([e for e in added if not e["unit"].get("reused")]) >= budget:
                continue
            y = ask(tgt, x); reused = False
        win = [h["id"] for h, v in zip(hyps, vals) if v == y]
        ent = {"id": f"{o}.res", "spec": S7._norm(by[o]["spec"]),
               "unit": {"resolves": o, "winners": win, "query": [enc(x), enc(y)], "hypotheses": [h["id"] for h in hyps], "reused": reused,
                        "hypothesis_specs": [S7._norm(h["spec"]) for h in hyps]}}
        added.append(ent)
    if added:
        if not after:
            QUERY_CAP = max(0, (QUERY_CAP or 0) - len([e for e in added if not e["unit"].get("reused")]))
        RESOLVED_OUT.extend(added)
    return library + added


def _resolve_after(dom, library, out_lib, res, ask, tasks, cap0):
    """AR45 (target_mode "after"): the task is solved first; the queries it left unused (same per-task cap) go to
    telling competing hypotheses apart - its own new error revisions first, then the library's contests."""
    used = max([r.get("queries", 0) for r in res.values()] or [0])
    left = max(0, (cap0 or 0) - used)
    budget = min(OPTS.get("target_query_max", 2), left)
    own = [(e.get("unit") or {}).get("revises", "").split(":")[-1] for e in out_lib
           if (e.get("unit") or {}).get("revises") and (e.get("unit") or {}).get("revision_kind") == "error"]
    if budget <= 0 and not OPTS.get("share_obs"):
        return []
    n0 = len(RESOLVED_OUT)
    _resolve_contests(dom, library + out_lib, ask, tasks, budget=budget, prefer=set(own), any_relevance=True)
    return RESOLVED_OUT[n0:]

def _know42(out_lib, res, O, fit, library):
    """AR42 (l3know): a claim revision is kept only when the supporting task's observations ground it; every output entry
    carries its structure id and its claim (target, version). Path-independent: applied to whatever produced the entry."""
    import l3know as KN
    vers = {e["id"]: ((e.get("unit") or {}).get("claim") or {}).get("version", 1) for e in library}
    laws = {e["id"]: e["spec"] for e in out_lib}
    claims = [(KN.base_target(((e.get("unit") or {}).get("claim") or {}).get("target") or e["id"]) if OPTS.get("coexist") else e["id"],
               S7._norm(e["spec"]), [(dec(x) if isinstance(x, list) else x, dec(y) if isinstance(y, list) else y)
                                     for x, y in AR.evidence(e.get("unit"))])
              for e in library if isinstance(e.get("unit"), dict)]
    out = []
    for e in out_lib:
        u = dict(e["unit"]) if isinstance(e.get("unit"), dict) else {}
        if u.get("revises"):
            sup = u.get("support")
            ok, gi = KN.grounded(S7._norm(laws[sup]) if sup in laws else None, S7._norm(e["spec"]), O(sup).all if sup in fit else [],
                                 claims=[c for c in claims if c[0] != sup])
            if sup in res:
                res[sup]["claim_gate"] = dict(gi, grounded=ok, revises=u["revises"])
                if not ok and res[sup].get("revision"):
                    res[sup]["revision"] = dict(res[sup]["revision"], held="ungrounded")
            if not ok:                                   # the structure stays as this task's knowledge; the claim stays
                u = {k: v for k, v in u.items() if k not in ("revises", "revision_kind")}
                u["held_revision_of"] = e["unit"]["revises"]
            else:
                tgt = u["revises"].split(":")[-1]
                u["claim"] = {"target": tgt, "version": vers.get(tgt, 1) + 1}
        else:
            u.setdefault("claim", {"target": e["id"], "version": 1})
        u["structure_id"] = KN.structure_id(e["spec"])
        out.append(dict(e, unit=u))
    return out

def _rep_of(spec):
    f = spec.get("form")
    return f if f in ("L2", "C1", "LC") else "search"


def _strategy_add(spec):
    k = _rep_of(spec)
    STRATEGY[k] = STRATEGY.get(k, 0) + 1; STRATEGY_DELTA[k] = STRATEGY_DELTA.get(k, 0) + 1


def _lc_first():
    """AR11 B: acquired representation first when experience says it answers more often than the base ones (strategy),
    or always (fixed_lc_first, the F11 control)"""
    if OPTS.get("fixed_lc_first"):
        return True
    if OPTS.get("strategy"):
        return STRATEGY.get("LC", 0) > STRATEGY.get("L2", 0) + STRATEGY.get("C1", 0)
    return False


CONCEPT_FORMS = ("L1", "L2", "L3", "L4x", "L4r", "C1", "C2", "LC")   # LC: AR10 (exists only with the lc option)


EXEC_FORMS = ("L1", "L2", "L3", "L4x", "L4r", "C1", "C2", "LC", "K2", "K4", "R", "FACT", "STRUCT", "REC", "SELF")   # S7.predictor dispatch


def _usable(v):
    """AR26: whether an adopted law is knowledge for later discovery. Before AR26 a whitelist of the search's own forms
    (CONCEPT_FORMS): laws adopted through construction (STRUCT, FACT) were never knowledge. knowledge_forms="construct"
    adds the construction forms; "any" = every executable law (a predictor exists), the producing path does not matter"""
    f = v.get("form")
    kf = OPTS.get("knowledge_forms")
    if f in CONCEPT_FORMS:
        return True
    if kf == "construct":
        return f in ("FACT", "STRUCT")
    if kf == "any_lazy":                       # AR27: executability from the predictor's dispatch table, nothing is built
        return f in EXEC_FORMS
    if kf == "any":
        if f in ("STRUCTURE", "STANDARD"):
            return False
        try:
            S7.predictor(v)
            return True
        except Exception:
            return False
    return False


KNOWLEDGE = [lambda: []]        # AR1: the session's knowledge list, set by session_ucs (rival laws use it)


def _unresolved(r, crit, unit):
    """AR1: rivals left at the query cap -> the claim is withheld (UNKNOWN); the hypothesis stays as knowledge"""
    if crit and crit.get("unresolved"):
        r["hypothesis"] = r["spec"]; r["spec"] = None; r["status"] = "UNKNOWN(unresolved rivals)"
        unit["unresolved_rivals"] = crit["unresolved"]


def _unsup_rec():
    return {"spec": None, "L_T": None, "status": "UNSUPPORTED(input/output format)", "families": [], "cegis": {},
            "queries": 0, "cpu": 0.0, "stage": None}


def _budgeted(r, fn):
    """EVAL1 interface: run fn within the task's remaining CPU budget; on overrun the task stops as UNKNOWN"""
    if TASK_CPU is None:
        return fn()
    if r.get("cpu_budget_hit"):
        return None, None
    left = TASK_CPU - r["cpu"]
    if left <= 0:
        r["cpu_budget_hit"] = True; r["status"] = "UNKNOWN(cpu budget)"
        return None, None
    signal.signal(signal.SIGPROF, _prof)
    signal.setitimer(signal.ITIMER_PROF, left, 0.25)                # re-fires every 0.25 s until the task stops
    try:
        return fn()
    except TaskBudget:
        r["cpu_budget_hit"] = True; r["status"] = "UNKNOWN(cpu budget)"
        return None, None
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)


def session_ucs(dom, fams, solved, lib_keys, res, O, inv_log):
    """SR11: acquired laws are hypothesis families from the start (U1) or never (U0); the failure-time C1 stage is
    replaced by one revisit of the unsolved tasks with all knowledge"""
    KNOW = MODE in ("U1", "C", "D", "L")
    units = dict(LIB_UNITS)
    extra_out = []

    def make_unit(dom, spec, obs, crit, stage):
        ds = SC13.scope(spec) if dom == "nat" else None
        u = C14.unit(spec, obs, crit, stage, units, ds)
        if RIVAL or REVISE or UNIFIED:
            u["evidence_points"] = [[x, y] for x, y in obs.all[:AR.NEVID]]
        if crit and crit.get("state"):
            u["critique_state"] = crit["state"]
            lim = crit["state"].get("defined_scope_limits")
            if lim:
                u["defined_scope"]["undefined_where_truth_representable"] = lim
        return u

    def library():
        return [(k, v) for k, v in solved.items() if _usable(v)] if KNOW else []
    KNOWLEDGE[0] = library

    def attempt(tid, stage, operators=True):
        r = res.setdefault(tid, {"spec": None, "L_T": None, "status": None, "families": [], "cegis": {}, "queries": 0,
                                 "cpu": 0.0, "stage": None})
        t0 = time.process_time(); obs = O(tid); q0 = obs.queries
        lib = library()

        def search():
            if MODE in ("C", "D", "L"):
                spec, log, deferred = K12.stage1(obs, dom, lib, r["cegis"], MODE, operators=operators)
                r["deferred"] = deferred
            else:
                spec, log = K11.stage1(obs, dom, lib, r["cegis"], operators=operators)
            r["families"].append([stage, len(lib), log])
            return spec
        spec, crit = _budgeted(r, lambda: criticised(dom, obs, r, search, units))
        r["cpu"] = round(r["cpu"] + time.process_time() - t0, 2); r["queries"] += obs.queries - q0
        r["L_D"] = round(S7.LD(obs), 1); r["scope"] = obs.scope
        if spec is not None:
            solved[tid] = spec
            r.update(spec=spec, L_T=round(S7.LT(spec, max(2, len(lib))), 1), stage=stage)
            units[tid] = r["unit"] = make_unit(dom, spec, obs, crit, stage)
            _unresolved(r, crit, units[tid])

    def revise_task(tid, obs, r):
        """AR1 H3: revise a premise when no knowledge explains the task; the revised law must pass the rivals check"""
        lib_units = [(k.split(":", 1)[-1], v, units.get(k)) for k, v in solved.items() if k in lib_keys]
        t0 = time.process_time()
        cands = AR.revise(obs, dom, lib_units)
        r["revision_candidates"] = len(cands)
        for cost, law, Gp, key in cands[:3]:
            p = S7.predictor(law)
            if not all(AR._safe(p, x) == y for x, y in obs.all):
                continue
            crit = AR.rivals_critique(law, obs, dom, library(), cap=QUERY_CAP)
            r.setdefault("critique", []).append({"law": law, "refuted": crit["refuted"], "cx": repr(crit["cx"]),
                                                "state": crit.get("state"), "queries": crit["queries"], "cpu": crit["cpu"]})
            if crit["refuted"]:
                obs.all.append((crit["cx"], obs.y(crit["cx"]))); continue
            if crit.get("unresolved"):
                r["status"] = "UNKNOWN(unresolved rivals)"; r["hypothesis"] = law
                return None, None
            G = next(v for k, v, u in lib_units if k == key)
            EG = AR.evidence(next(u for k, v, u in lib_units if k == key))
            kind = AR.revision_kind(G, Gp, EG, dom)
            r["revision"] = {"revises": key, "kind": kind, "cpu": round(time.process_time() - t0, 3)}
            entry = {"id": f"{tid}.rev", "spec": Gp, "unit": {"revises": key, "revision_kind": kind, "support": tid,
                                                              "evidence_points": [[x, y] for x, y in EG]}}
            return law, entry, crit
        return None, None

    for tid in fams:
        attempt(tid, "1")
    # SR12 change 1: one revisit at the end of the session (the SR11 contract); its operator families are not re-run,
    # because on the same observations they return the same result (nothing), so only knowledge families are searched

    def accept_fn(obs):
        ld = S7.LD(obs)
        return lambda spec: S7.LT(spec, len(solved)) < ld

    def stage(name, fn):
        for tid in fams:
            if tid in solved:
                continue
            r = res[tid]; t0 = time.process_time(); obs = O(tid); q0 = obs.queries

            def search():
                try:
                    sp = fn(tid, obs, r)
                except MemoryError:
                    sp = None
                return sp if sp is not None and accept_fn(obs)(sp) else None
            spec, crit = _budgeted(r, lambda: criticised(dom, obs, r, search, units))
            r["cpu"] = round(r["cpu"] + time.process_time() - t0, 2); r["queries"] += obs.queries - q0
            if spec is not None:
                solved[tid] = spec; r.update(spec=spec, L_T=round(S7.LT(spec, len(solved)), 1), stage=name)
                units[tid] = r["unit"] = make_unit(dom, spec, obs, crit, name)
                _unresolved(r, crit, units[tid])

    if dom == "rel":
        stage("C2", lambda tid, obs, r: fit_c2_goal(obs, r.setdefault("cegis", {})))
    o0 = O(fams[0])
    consts, _ = Z.invent_constants([x for x, _ in o0.all], len(o0.boundary))
    inv_log["session"] = {"constants": [[repr(t), v, s] for t, v, s in consts]}
    stage("K", lambda tid, obs, r: Z.fit_K(obs, consts, human=False))
    if KNOW:
        for tid in fams:
            if tid not in solved:
                attempt(tid, "revisit", operators=False)
    if REVISE:
        for tid in fams:
            if tid not in solved and not res[tid].get("cpu_budget_hit"):
                r = res[tid]; t0 = time.process_time(); obs = O(tid); q0 = obs.queries
                got = _budgeted(r, lambda: revise_task(tid, obs, r))
                r["cpu"] = round(r["cpu"] + time.process_time() - t0, 2); r["queries"] += obs.queries - q0
                if got and got[0] is not None:
                    law, rev_entry = got[0], got[1]
                    solved[tid] = law; r.update(spec=law, stage="revision")
                    units[tid] = r["unit"] = make_unit(dom, law, obs, got[2] if len(got) > 2 else None, "revision")
                    extra_out.append(rev_entry)
    if MODE == "D":
        for tid in fams:
            if tid not in solved and res[tid].get("deferred"):
                res[tid]["status"] = "UNKNOWN(knowledge deferred)"
    out_lib = [{"id": k, "spec": v, **({"unit": units[k]} if k in units else {})} for k, v in solved.items() if k not in lib_keys]
    out_lib += extra_out
    return res, out_lib, inv_log


class EvidenceObs:
    """AR2: a knowledge item's stored evidence as an observation set (no oracle: unknown labels stay unknown)"""
    def __init__(self, ev):
        self.fit, self.all, self.known = list(ev), list(ev), dict(ev)
        self.queries, self.denied, self.boundary, self.excluded, self.scope = 0, 0, [], [], None

    def y(self, v):
        return self.known.get(v)

    def _get(self, v):
        return self.known.get(v)


def _vals(spec, pts):
    p = S7.predictor(spec)
    return [AR._safe(p, x) for x in pts]


STRUCT_KNOWN = {}        # AR21: structure knowledge carried in the library (form STRUCTURE), per domain
STRUCT_OUT = []          # AR21: structure knowledge computed in this session (returned with the library)


def _struct(obs, dom, r, want=None, only=None):
    """AR21: structural construction (l3struct); base/distinguishing queries in phase 'construct', checks in 'verify'"""
    import l3struct as LS
    if dom not in ("list", "nat", "rel"):
        return None
    t0 = time.process_time()
    loaded = dom in LS.CACHE

    def ask(x, phase):
        PHASE[0] = phase
        try:
            return obs.y(x)
        finally:
            PHASE[0] = "discover"
    prof = None
    if os.environ.get("AR29_PROF"):             # diagnosis only (AR29): where the construction CPU goes
        import cProfile
        prof = cProfile.Profile(); prof.enable()
    try:
        sp, info = LS.construct(dom, list(obs.all), lambda x: ask(x, "construct"), lambda x: ask(x, "verify"),
                                known=STRUCT_KNOWN.get(dom), want=want, only=only)
    except Exception as e:
        sp, info = None, {"error": repr(e)[:200]}
    if prof is not None:
        import io, pstats
        prof.disable(); buf = io.StringIO()
        pstats.Stats(prof, stream=buf).sort_stats("cumulative").print_stats(14)
        r["struct_profile"] = buf.getvalue()[-3000:]
    info["cpu"] = round(time.process_time() - t0, 3)
    info["stats"] = dict(LS.STATS)
    r.setdefault("struct_calls", []).append({k: info.get(k) for k in ("want", "accepted", "queries", "cpu", "tried", "coverage")})
    r["struct"] = info
    if not loaded and dom not in STRUCT_KNOWN and dom in LS.CACHE and not any(e["id"] == f"structure_{dom}" for e in STRUCT_OUT):
        STRUCT_OUT.append({"id": f"structure_{dom}", "spec": LS.export(dom)})
    return sp


def _fact(obs, dom, r):
    """AR24: enumeration-free fact decomposition (l3facts) as the representation covering rel at every size;
    representative-fact queries and size checks in phase 'construct'; its observations stay in the common evidence"""
    import l3facts as LF
    LF.FIT_FALLBACK = True
    LF.UNIT_BASE = bool(OPTS.get("unit_base"))
    t0 = time.process_time()
    q0 = obs.queries

    def ask(x):
        PHASE[0] = "construct"
        try:
            return obs.y(x)
        finally:
            PHASE[0] = "discover"
    try:
        F, info = LF.construct(dom, [(x, y) for x, y in obs.all if y is not None], ask)
    except Exception as e:
        F, info = None, {"why": "error " + repr(e)[:160]}
    info = {k: v for k, v in info.items() if k != "alive"}
    info.update(cpu=round(time.process_time() - t0, 4), queries=obs.queries - q0)
    if F is not None and not all(AR._safe(F, x) == y for x, y in obs.all if y is not None):
        info["why"], F = "inconsistent with common evidence", None
    r["fact"] = info
    r["construct_points"] = r.get("construct_points", 0) + info["queries"]
    return LF.to_spec(F, info.get("status")) if F is not None else None


EQUIV_FORMS = ("L1", "L2", "L3", "L4x", "L4r", "C1", "C2", "LC", "FACT")   # equivariant by construction over equivariant parts
EQUIV_CHECKED = {}


def _equivariant_law(spec):
    """AR28: True if the law is carrier-equivariant: by construction for EQUIV_FORMS whose concepts / operations are
    themselves equivariant; otherwise (STRUCT, K, R, ...) by an exhaustive check on n <= 3 (cached by content)"""
    import l3equiv as EQ
    f = spec.get("form")
    if f in EQUIV_FORMS:
        subs = []
        if isinstance(spec.get("concept"), dict):
            subs.append(spec["concept"])
        if isinstance(spec.get("ops"), dict):
            subs += [v for v in spec["ops"].values() if isinstance(v, dict)]
        return all(_equivariant_law(v) for v in subs)
    key = json.dumps(spec, sort_keys=True, default=str)
    if key not in EQUIV_CHECKED:
        try:
            EQUIV_CHECKED[key] = EQ.equivariant_exhaustive(S7.predictor(S7._norm(spec)))
        except Exception:
            EQUIV_CHECKED[key] = False
    return EQUIV_CHECKED[key]


def _inexpressible(obs, lib, r):
    """AR28: a proof that no law of the search language (base operations, terms, fixpoints, concepts and operations over
    the current knowledge) reproduces the observations: every part is equivariant and an observation is not. Returns the
    witness or None. A proof is conditional on the language: new non-equivariant knowledge reopens the task."""
    import l3equiv as EQ
    t0 = time.process_time()
    ev0 = [(x, y) for x, y in obs.all if y is not None]
    w = EQ.violation(ev0)
    rec = {"witness": None, "language_equivariant": None, "n_checked": len(ev0)}
    if w is not None:
        rec["witness"] = repr(w)[:240]
        rec["language_equivariant"] = all(_equivariant_law(v) for _, v in lib)
        n = w[1][0]
        if n <= 4:
            G = EQ.symmetry_group([(x, y) for x, y in obs.all if y is not None], n)
            rec["observed_symmetry"] = {"n": n, "group_order": len(G), "full_order": math.factorial(n)}
    rec["cpu"] = round(time.process_time() - t0, 4)
    r["inexpressible"] = rec
    return w if (w is not None and rec["language_equivariant"]) else None


SIZE_PRESERVING = {}


def _no_constants(dom, P):
    """AR30: a constant is a term of x with one value on every point of P. If every operation of the domain keeps the
    size component of its arguments (checked once per process on samples of each size, kept as structure knowledge),
    every term's value has the size of x; points of two sizes then have no common value, so no constant exists."""
    if dom != "rel":
        return False
    if dom not in SIZE_PRESERVING:
        import random as _r
        rg = _r.Random("AR30-size"); ok = True
        for n in (1, 2, 3, 4):
            for _ in range(20):
                a, b = (n, rg.getrandbits(n * n)), (n, rg.getrandbits(n * n))
                ok &= all((f(a) or (None,))[0] == n for f in loop2.UNARY.values())
                ok &= all((f(a, b) or (None,))[0] == n for f in loop2.BINARY.values())
        SIZE_PRESERVING[dom] = ok
    sizes = {x[0] for x in P if isinstance(x, tuple) and len(x) == 2}
    proved = SIZE_PRESERVING[dom] and len(sizes) >= 2 and all(isinstance(x, tuple) and len(x) == 2 for x in P)
    CONSTS_PROVED[0] += proved
    return proved


CONSTS_PROVED = [0]


def _after_proof(obs, dom, r):
    """AR29: after an equivariance proof (search and FACT excluded), the only remaining path is l3struct's set
    representation; run it only if its observation lower bound fits the remaining budget"""
    if OPTS.get("struct_feasibility") and not _struct_feasible(obs, dom, r):
        r["status"] = "UNSOLVED(inexpressible: equivariance; l3struct below budget)"
        return None
    Hs = _struct(obs, dom, r, want="partial")
    if Hs is None:
        r["status"] = "UNSOLVED(inexpressible: equivariance)"
    return Hs


def _budget_left():
    """construction queries still allowed by the task's contract (query cap, verification reserve)"""
    if QUERY_CAP is None:
        return 10 ** 9
    used = sum(QBY.values()); nonv = sum(v for k, v in QBY.items() if k != "verify")
    rv = OPTS.get("reserve") or 0
    return max(0, min(QUERY_CAP - used, QUERY_CAP - rv - nonv))


def _struct_feasible(obs, dom, r):
    """AR29: a lower bound on the observations l3struct's set representation must make. Its base images (JI and minima)
    are obtained by observation or by transfer along automorphisms consistent with the evidence; every orbit (under the
    group generated by the evidence-consistent carrier permutations, a superset of any group the construction can keep)
    without an observed point costs at least one query. Infeasible if the bound exceeds the remaining budget for every
    set operation. Cheap: no automorphism computation."""
    if dom != "rel":
        return True
    import l3struct as LS, l3equiv as EQ
    t0 = time.process_time()
    S_ = LS.structure(dom, STRUCT_KNOWN.get(dom))
    ev = [(x, y) for x, y in obs.all if y is not None]
    seen = {x for x, _ in ev}
    G = {}
    need = {}
    for g, o in S_["ops"].items():
        if o["rep"] != "set" or o.get("coverage", 0) >= 1.0:
            continue
        base = [tuple(b) if isinstance(b, list) else b for b in list(o["JI"]) + list(o["mins"])]
        parent = {b: b for b in base}

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]; a = parent[a]
            return a
        for b in base:
            n = b[0]
            if n not in G:
                G[n] = EQ.symmetry_group(ev, n) if n <= 4 else []
            for p in G[n]:
                q = EQ.perm(b, p)
                if q in parent:
                    parent[find(q)] = find(b)
        orbits = {}
        for b in base:
            orbits.setdefault(find(b), []).append(b)
        need[g] = sum(1 for orb in orbits.values() if not any(b in seen for b in orb))
    left = _budget_left()
    ok = (not need) or any(v <= left for v in need.values())
    r["struct_feasibility"] = {"need_lb": need, "available": left, "feasible": ok, "cpu": round(time.process_time() - t0, 4)}
    return ok


def _reassess(obs, lib, r):
    """AR31: incremental re-evaluation of the inexpressibility proof on the common evidence after a path added
    observations (no query). Only the observations not yet checked are tested against the rest; earlier results are
    kept (the language condition is re-checked only if the knowledge changed, which it does not within a task)."""
    import l3equiv as EQ
    t0 = time.process_time()
    st = r.setdefault("_eq_state", {"checked": 0})
    ev = [(x, y) for x, y in obs.all if y is not None]
    if st["checked"] == 0:                         # the session-start check (_inexpressible) covered the initial evidence
        st["checked"] = (r.get("inexpressible") or {}).get("n_checked", 0)
    old, new = ev[:st["checked"]], ev[st["checked"]:]
    w = EQ.violation_incremental(old, new) if new else None
    st["checked"] = len(ev)
    rec = r.setdefault("reassess", {"calls": 0, "new_checked": 0, "cpu": 0.0, "witness": None})
    rec["calls"] += 1; rec["new_checked"] += len(new)
    proved = False
    if w is not None:
        rec["witness"] = repr(w)[:240]
        leq = all(_equivariant_law(v) for _, v in lib)
        rec["language_equivariant"] = leq
        proved = leq
        if proved:
            ie = r.setdefault("inexpressible", {})
            ie.update(witness=repr(w)[:240], language_equivariant=True, via="reassess")
    rec["cpu"] = round(rec["cpu"] + time.process_time() - t0, 4)
    return proved


def _active_witness(obs, lib, r):
    """AR29: after FACT fails, one observation of a permuted fit input. A violation is an equivariance proof
    (with the language certified); agreement is recorded as 'no refutation', never as equivariance"""
    import l3equiv as EQ
    rec = (r.get("inexpressible") or {})
    if rec.get("witness") or _budget_left() < 1:
        return None
    seen = {x for x, _ in obs.all}
    cand = sorted([x for x, y in obs.all if y is not None and EQ._isrel(x) and 2 <= x[0] <= 3], key=lambda x: (-x[0], x))
    for x in cand:
        for p in ((1, 0, 2)[:x[0]], (0, 2, 1)[:x[0]] if x[0] == 3 else None):
            if p is None:
                continue
            x2 = EQ.perm(x, p)
            if x2 == x or x2 in seen:
                continue
            PHASE[0] = "construct"
            try:
                obs.y(x2)
            finally:
                PHASE[0] = "discover"
            r["active_witness"] = {"queried": repr(x2), "refuted": None}
            w = _inexpressible(obs, lib, r)
            r["active_witness"]["refuted"] = w is not None
            return w
    return None


def _gate(H, st, obs, r):
    """AR25 B: one adoption criterion whatever path produced H (search, revision, l3struct, FACT): H must reproduce every
    observation any path collected in this task (fit, boundary, frontier, construction and search queries)"""
    t0 = time.process_time()
    rec = {"form": H.get("form"), "points": 0, "rejected": False}
    try:
        p = S7.predictor(S7._norm(H))
        pts = [(x, y) for x, y in obs.all if y is not None]
        pts += [(x, y) for x, y in obs.known.items() if y is not None and y is not _DENIED and (x, y) not in pts]
        rec["points"] = len(pts)
        bad = sum(1 for x, y in pts if AR._safe(p, x) != y)
    except Exception as e:
        bad, rec["error"] = 1, repr(e)[:120]
    rec["inconsistent"] = bad
    rec["cpu"] = round(time.process_time() - t0, 4)
    r["gate"] = rec
    if bad:
        rec["rejected"] = True
        r["status"] = "UNSOLVED(gate)"
        return None, None
    return H, st


def _common_check(H, obs, dom, r):
    """AR24 (4): a hypothesis from any path is accepted only if it agrees with every observation any path collected;
    a competing hypothesis consistent with the same evidence (if one exists) is separated by one distinguishing query"""
    t0 = time.process_time()
    rec = {"points": len(obs.all), "construct_points": r.get("construct_points", 0), "rejected": False, "distinguishing": 0}
    try:
        p = S7.predictor(S7._norm(H))
        bad = [x for x, y in obs.all if y is not None and AR._safe(p, x) != y]
    except Exception as e:
        bad, rec["error"] = [None], repr(e)[:120]
    if bad:
        rec["rejected"] = True
    rec["cpu"] = round(time.process_time() - t0, 4)
    r["common_check"] = rec
    return None if bad else H


def session_ar2(dom, fams, solved, lib_keys, res, O, inv_log):
    """AR2: discovery, verification and revision are the same pipeline under different objective conditions
    (l3s7_axiom.EXCLUDE checked at every acceptance point)."""
    units = dict(LIB_UNITS)
    extra_out = []
    o0 = O(fams[0])
    if OPTS.get("lazy_k"):                      # AR4: constants are invented only when the K family is needed
        if OPTS.get("consts_snapshot"):         # AR8 A: the lazy invention reads the session-start observations
            P0, nb0 = [x for x, _ in o0.all], len(o0.boundary)   # (= the eager invention); later labels do not change it
            if OPTS.get("consts_proof") and _no_constants(dom, P0):
                consts = []                       # AR30: no term of x is constant on P (proof, no enumeration)
            elif OPTS.get("consts_bound"):          # AR31: the largest useful constant term follows from the bound
                consts = SS.LazyConsts(lambda lim=None: Z.invent_constants(P0, nb0, max_size=lim)[0], sized=True)
            else:
                consts = SS.LazyConsts(lambda: Z.invent_constants(P0, nb0)[0])
        else:
            consts = SS.LazyConsts(lambda: Z.invent_constants([x for x, _ in o0.all], len(o0.boundary))[0])
    else:
        consts, _ = Z.invent_constants([x for x, _ in o0.all], len(o0.boundary))

    def knowledge():
        return [(k, v) for k, v in solved.items() if k in lib_keys and _usable(v)]

    def discover(obs, lib, r):
        spec, log, _ = K12.stage1(obs, dom, lib, r.setdefault("cegis", {}), "L")
        r.setdefault("pipeline_calls", 0); r["pipeline_calls"] += 1
        ld, nl = S7.LD(obs), max(2, len(lib))
        if spec is None and dom == "rel":
            sp = fit_c2_goal(obs, r["cegis"])
            spec = sp if sp is not None and S7.LT(sp, nl) < ld else None
        if spec is None:
            sp = Z.fit_K(obs, SS._consts(consts), human=False)
            spec = sp if sp is not None and S7.LT(sp, nl) < ld else None
        return spec

    def conditional(obs, lib, r, cond):
        S7.EXCLUDE = cond
        ph, PHASE[0] = PHASE[0], ("rival" if PHASE[0] != "revise" else "revise")
        try:
            return discover(obs, lib, r)
        finally:
            S7.EXCLUDE = None; PHASE[0] = ph

    def verify(H, obs, lib, r):
        """principle 1: a rival that refutes H and fits the answer becomes the next hypothesis (no re-synthesis)"""
        U, m_obs = AR.unlabelled(obs, dom)
        ev = r.setdefault("verify", [])
        while H is not None:
            hu = _vals(H, U)
            for i, u in enumerate(U):                      # law-semantic distinguishing input (SR15)
                if hu[i] is None and K13.scale(u) <= m_obs and u not in obs.known:
                    if QUERY_CAP is not None and obs.queries >= QUERY_CAP:
                        return H, "unresolved"
                    ph, PHASE[0] = PHASE[0], "verify"
                    y = obs.y(u); PHASE[0] = ph
                    if y is not None and not C15._big(y):
                        _audit(H, lib, r, u)
                        obs.all.append((u, y)); ev.append(["undefined-in-scale refutes", H.get("form")])
                        H = discover(obs, lib, r); break
            else:
                cond = lambda sp, hu=hu: not any(a is not None and b is not None and a != b for a, b in zip(_vals(sp, U), hu))
                c0 = _cuts(obs)
                S7.SCOPE_PTS = list(U) if OPTS.get("scope_dedup") else None
                try:
                    R = conditional(obs, lib, r, cond)
                finally:
                    S7.SCOPE_PTS = None
                cut = _cuts(obs) != c0
                if R is None:
                    ev.append(["no rival", H.get("form"), "cut" if cut else "complete"])
                    r["evidence"] = {"state": "HYPOTHESIS" if cut else "VERIFIED", "scope": f"observations + U{len(U)} (scale <= {m_obs})",
                                     "rival_search_cut": cut, "scope_keyed": bool(OPTS.get("scope_dedup")),
                                     "premises": ["law: L(T) < L(D) (compression)", "families: pipeline forms within their size bounds"]}
                    if cut and OPTS.get("exhaustive"):
                        return H, "hypothesis"
                    return H, "verified"
                ru = _vals(R, U)
                idx = [i for i in range(len(U)) if ru[i] is not None and hu[i] is not None and ru[i] != hu[i]]
                nl = max(2, len(lib))
                ev.append(["rival", H.get("form"), round(S7.LT(H, nl), 1), R.get("form"), round(S7.LT(R, nl), 1), len(idx),
                           json.dumps(R, default=str)[:400]])
                i = min(idx, key=lambda j: (K13.scale(U[j]), j))
                if QUERY_CAP is not None and obs.queries >= QUERY_CAP and U[i] not in obs.known:
                    ev.append(["unresolved", H.get("form"), R.get("form")]); return H, "unresolved"
                ph, PHASE[0] = PHASE[0], "verify"
                y = obs.y(U[i]); PHASE[0] = ph
                obs.all.append((U[i], y))
                if hu[i] == y:
                    ev.append(["rival refuted", R.get("form")]); continue
                _audit(H, lib, r, U[i])
                if ru[i] == y and E8.first_fail(R, obs) is None:
                    ev.append(["rival reused", H.get("form"), R.get("form")]); H = R; continue
                ev.append(["both refuted", H.get("form"), R.get("form")])
                H = discover(obs, lib, r)
                if H is not None:
                    ev.append(["rediscovered", H.get("form")])
                continue
        return None, "no hypothesis"

    def revise(tid, obs, r, keys=None):
        """principle 2: alternatives of a knowledge item from the same search on its own evidence
        (AR3 e: keys = the audited memories only)"""
        xs = [x for x, _ in obs.all]
        for key, G in knowledge():
            if keys is not None and key not in keys:
                continue
            unit = units.get(key)
            EG = AR.evidence(unit)
            if not EG:
                continue
            obsG = EvidenceObs(EG)
            gt = _vals(G, xs)
            libG = [(k, v) for k, v in knowledge() if k != key]
            if G.get("form") == "C1":
                libG.append(("prem:" + key, G["concept"]))
            alts = []
            for _ in range(3):
                cond = lambda sp, gt=gt, alts=alts: (lambda v: v == gt or any(v == a for a in alts))(_vals(sp, xs))
                Gp = conditional(obsG, libG, r, cond)
                if Gp is None:
                    break
                alts.append(_vals(Gp, xs))
                rk = "rev:" + key.split(":", 1)[-1]
                lib2 = [(k, v) for k, v in knowledge() if k != key] + [(rk, Gp)]
                L = discover(obs, lib2, r)
                if L is None:
                    continue
                L, st = verify(L, obs, lib2, r)
                if L is None:
                    continue
                if st in ("unresolved", "hypothesis"):
                    r["status"] = "UNKNOWN(unresolved rivals)" if st == "unresolved" else "UNKNOWN(hypothesis)"; r["hypothesis"] = L
                    return None
                uses = rk in json.dumps(L)
                D = [x for x, _ in obs.all if AR._safe(S7.predictor(G), x) != AR._safe(S7.predictor(Gp), x)]
                mG = max(K13.scale(x) for x, _ in EG)
                kind = ("error" if any(K13.scale(x) <= mG for x in D) else "scope") if uses and D else None
                if uses:
                    r["revision"] = {"revises": key.split(":", 1)[-1], "kind": kind, "disagreement_points": len(D)}
                    extra_out.append({"id": f"{tid}.rev", "spec": Gp,
                                      "unit": {"revises": key.split(":", 1)[-1], "revision_kind": kind, "support": tid,
                                               "evidence_points": [[x, y] for x, y in EG]}})
                return L
        return None

    setup = round(time.process_time(), 2)        # AR3 a: process start, request and constant invention are charged to the
    for j, tid in enumerate(fams):              # first task's budget (external 25 s limit = budget + setup otherwise)
        r = res.setdefault(tid, {"spec": None, "L_T": None, "status": None, "families": [], "cegis": {}, "queries": 0,
                                 "cpu": setup if j == 0 else 0.0, "stage": None, "setup_cpu": setup if j == 0 else 0.0})
        _task_start(OPTS)
        obs = O(tid); t0 = time.process_time(); q0 = obs.queries
        lib = knowledge()

        def run():
            if OPTS.get("ss"):                             # AR4 B: semantic space substrate (discovery + verification)
                def ph(p):
                    PHASE[0] = p
                PHASE[0] = "discover"
                left = (TASK_CPU or 24) - r["cpu"] - (time.process_time() - t0)
                SS.ABLATE = set(OPTS.get("ablate") or [])
                SS.TARGETED = bool(OPTS.get("targeted"))
                SS.LAZY_K = bool(OPTS.get("lazy_k"))
                SS.PROBES = int(OPTS.get("probe") or 0)
                SS.SEMANTIC = bool(OPTS.get("semantic"))
                SS.SINGLE_RULE = bool(OPTS.get("single_rule"))
                SS.LOW_FIRST = bool(OPTS.get("low_first"))
                SS.EVIDENCE_ALL = bool(OPTS.get("evidence_all"))
                SS.EVIDENCE_K = bool(OPTS.get("evidence_k"))
                SS.PROBE_UNTESTED = bool(OPTS.get("probe_untested"))
                SS.LAZY_CHAIN = bool(OPTS.get("lazy_chain"))
                SS.CHAIN_GATE = bool(OPTS.get("chain_gate"))
                SS.GATE_ALL = bool(OPTS.get("gate_all"))
                SS.LC = bool(OPTS.get("lc"))
                SS.TRACE = bool(OPTS.get("trace"))
                SS.LC_FIRST = _lc_first()                # AR11 B: learned (strategy) or fixed (F11) representation order
                SS.CHAIN_VIRTUAL = bool(OPTS.get("chain_virtual"))
                SS.VIRTUAL_RANK = bool(OPTS.get("virtual_rank"))
                SS.NO_RESEARCH = bool(OPTS.get("no_research"))
                if OPTS.get("struct") == "first":            # AR21: structural construction before the search
                    Hs = _struct(obs, dom, r)
                    if Hs is not None:
                        return Hs, "verified"
                if OPTS.get("struct") == "evidence" and dom in ("list", "nat", "rel"):   # AR23: scope + applicability
                    import l3struct as LS
                    S_ = LS.structure(dom, STRUCT_KNOWN.get(dom))
                    if dom not in STRUCT_KNOWN and not any(e["id"] == f"structure_{dom}" for e in STRUCT_OUT):
                        STRUCT_OUT.append({"id": f"structure_{dom}", "spec": LS.export(dom)})
                    app = LS.applicability(dom, list(obs.all), STRUCT_KNOWN.get(dom))
                    r["applicability"] = {g: {k: v for k, v in a.items() if k != "consistent"} for g, a in app.items()}
                    first = [g for g, o in S_["ops"].items() if o.get("coverage", 0) >= 1.0 and app.get(g, {}).get("status") == "supported"]
                    r["struct_allowed_later"] = [g for g, a in app.items() if a["status"] != "refuted" and g not in first]
                    if first:
                        Hs = _struct(obs, dom, r, only=first)
                        if Hs is not None:
                            r["search_skipped"] = True
                            return Hs, "verified"
                if OPTS.get("inexpr") and dom == "rel":       # AR28: inexpressibility in the (equivariant) search language
                    got_ = _inexpressible(obs, lib, r)
                    if got_ is not None:
                        Hs = _after_proof(obs, dom, r)          # the budget goes to the one non-equivariant path
                        return (Hs, "verified") if Hs is not None else (None, None)
                if OPTS.get("struct") == "unified" and dom in ("list", "nat", "rel"):   # AR24: C22 order; FACT covers rel
                    import l3struct as LS
                    S_ = LS.structure(dom, STRUCT_KNOWN.get(dom))
                    if dom not in STRUCT_KNOWN and not any(e["id"] == f"structure_{dom}" for e in STRUCT_OUT):
                        STRUCT_OUT.append({"id": f"structure_{dom}", "spec": LS.export(dom)})
                    if any(o.get("coverage", 0) >= 1.0 for o in S_["ops"].values() if o["rep"] != "none"):
                        Hs = _struct(obs, dom, r, want="full")
                        if Hs is not None:
                            r["search_skipped"] = True
                            return Hs, "verified"
                    if dom == "rel":
                        Hf = _fact(obs, dom, r)
                        if Hf is not None:
                            r["search_skipped"] = True
                            return Hf, "verified"
                        if OPTS.get("reassess") and OPTS.get("inexpr") and _reassess(obs, lib, r):   # AR31: common evidence
                            Hs = _after_proof(obs, dom, r)
                            return (Hs, "verified") if Hs is not None else (None, None)
                        if OPTS.get("active_witness") and OPTS.get("inexpr") and _active_witness(obs, lib, r):   # AR29
                            Hs = _after_proof(obs, dom, r)
                            return (Hs, "verified") if Hs is not None else (None, None)
                if OPTS.get("diag_fact") and dom == "rel":   # AR25 A diagnostic: FACT's observations without FACT's answer
                    n0 = len(obs.all)
                    _fact(obs, dom, r)
                    if OPTS["diag_fact"] == "hide":
                        del obs.all[n0:]
                    r["diag_fact_points"] = len(obs.all) - n0
                if OPTS.get("struct") in ("scoped", "unified25"):   # AR22: a covering representation -> construct first
                    import l3struct as LS
                    if dom in ("list", "nat", "rel"):
                        S_ = LS.structure(dom, STRUCT_KNOWN.get(dom))
                        if dom not in STRUCT_KNOWN and not any(e["id"] == f"structure_{dom}" for e in STRUCT_OUT):
                            STRUCT_OUT.append({"id": f"structure_{dom}", "spec": LS.export(dom)})
                        if any(o.get("coverage", 0) >= 1.0 for o in S_["ops"].values() if o["rep"] != "none"):
                            Hs = _struct(obs, dom, r, want="full")
                            if Hs is not None:
                                r["search_skipped"] = True
                                return Hs, "verified"
                ts0 = time.process_time()
                H, st, rec = SS.solve(obs, dom, lib, r["cegis"], consts, fit_c2_goal, left, m=OPTS.get("pool", SS.M_POOL),
                                      cap=QUERY_CAP, evidence=bool(OPTS.get("evidence")), ask_phase=ph)
                r["search_cpu"] = round(time.process_time() - ts0, 3)
                PHASE[0] = "discover"
                if OPTS.get("struct") == "unified" and H is not None and st != "unsolved":   # AR24 (4): common verification
                    H = _common_check(H, obs, dom, r)
                    if H is None:
                        st = None
                r["evidence"] = rec
                if st == "unsolved":
                    H, st = None, None
                if H is not None and OPTS.get("maintain") and lib and not AR.refs(H):   # AR40: maintenance apart from the path
                    left = (TASK_CPU or 24) - r["cpu"] - (time.process_time() - t0)
                    Hm, minfo = SS.maintain(obs, dom, lib, lambda k: AR.evidence(units.get(k)), H, left, m=OPTS.get("pool", SS.M_POOL))
                    r["maintenance"] = {k: v for k, v in minfo.items() if k != "alternative"}
                    if Hm is not None:
                        r["revision"] = dict(r["maintenance"], via="maintenance")
                        extra_out.append({"id": f"{tid}.rev", "spec": minfo["alternative"],
                                          "unit": {"revises": minfo["revises"], "revision_kind": minfo["kind"], "support": tid,
                                                   "evidence_points": [[x, y] for x, y in AR.evidence(units.get(minfo["key"]))]}})
                        return Hm, "verified"
                if H is None and REVISE and OPTS.get("ss_revise"):     # AR4 C: revision in the same semantic space
                    PHASE[0] = "revise"
                    left = (TASK_CPU or 24) - r["cpu"] - (time.process_time() - t0)
                    H2, info, rec2 = SS.revise(obs, dom, lib, lambda k: AR.evidence(units.get(k)), r["cegis"], consts,
                                               fit_c2_goal, left, m=OPTS.get("pool", SS.M_POOL), cap=QUERY_CAP,
                                               evidence=bool(OPTS.get("evidence")), ask_phase=ph)
                    PHASE[0] = "discover"
                    r["revision_search"] = {k: v for k, v in info.items() if k != "alternative"}
                    if H2 is not None:
                        r["revision"] = {k: v for k, v in info.items() if k != "alternative"}
                        r["evidence"] = rec2
                        extra_out.append({"id": f"{tid}.rev", "spec": info["alternative"],
                                          "unit": {"revises": info["revises"], "revision_kind": info["kind"], "support": tid,
                                                   "evidence_points": [[x, y] for x, y in AR.evidence(units.get(info["key"]))]}})
                        return H2, "verified"
                if H is None and OPTS.get("struct") == "evidence" and r.get("struct_allowed_later"):   # AR23
                    Hs = _struct(obs, dom, r, only=r["struct_allowed_later"])
                    if Hs is not None:
                        return Hs, "verified"
                if H is None and OPTS.get("struct") in ("fallback", "scoped", "unified", "unified25") and \
                        (not OPTS.get("struct_feasibility") or _struct_feasible(obs, dom, r)):   # AR21/22/24/25; AR29 shared bound
                    Hs = _struct(obs, dom, r, want="partial" if OPTS.get("struct") in ("scoped", "unified", "unified25") else None)
                    if Hs is not None:
                        return Hs, "verified"
                if H is None and OPTS.get("struct") == "unified25" and dom == "rel":   # AR25: FACT after the C22 order fails
                    Hf = _fact(obs, dom, r)
                    if Hf is not None:
                        return Hf, "verified"
                if H is None and OPTS.get("invent") and dom == "nat":   # AR47: the representation ran out -> invent
                    import l3invent as INV
                    PHASE[0] = "invent"
                    left = max(0.5, (TASK_CPU or 24) - r["cpu"] - (time.process_time() - t0) - 1.0)
                    ev = r.get("evidence") or {}
                    why = "budget" if (ev.get("exact_cut") or ev.get("search_cut")) else "inexpressible-within-bound"
                    if OPTS.get("invent_small"):            # AR47b: the probe and checks sized to the queries left
                        INV.CONF.update(small=OPTS["invent_small"], pairs=OPTS.get("invent_pairs", 5), verify=OPTS.get("invent_verify", 1))
                    Hi, iinfo = (INV.standard if OPTS.get("invent") == "std" else INV.discover)(obs, left)
                    PHASE[0] = "discover"
                    r["invention"] = dict(iinfo, trigger=why, mode=OPTS.get("invent"), found=Hi is not None)
                    if Hi is not None:
                        return Hi, "verified"
                if H is None and OPTS.get("invent_list") and dom == "list":   # AR48: the form in another domain
                    import l3transfer as TR
                    PHASE[0] = "invent"
                    tt = time.process_time()
                    src = [e for e in FOREIGN if (e.get("spec") or {}).get("form") == "REC"]
                    if OPTS["invent_list"] == "generic":       # GEN48: the form declared; simplest measure first
                        gate, ms, sigs = True, TR.measures("list"), []
                    else:                                       # T48 / X48 / NOSRC48: opened and ordered by source laws
                        sigs = TR.source_signatures(src)
                        gate = bool(sigs)
                        ms = TR.order("list", sigs) if gate else []
                    tr = {"mode": OPTS["invent_list"], "source_laws": len(src), "signatures": sorted(set(sigs)), "gate": gate,
                          "n_measures": len(ms), "prep_cpu": round(time.process_time() - tt, 3)}
                    if gate:
                        left = max(0.5, (TASK_CPU or 24) - r["cpu"] - (time.process_time() - t0) - 1.0)
                        q_in = obs.queries
                        Hi, iinfo = TR.discover(obs, left, ms)
                        tr.update(iinfo, found=Hi is not None, q_in=q_in, q_out=obs.queries, cap=QUERY_CAP, qby=dict(QBY),
                                  denied_now=_phase_denied())
                    PHASE[0] = "discover"
                    r["invention"] = tr
                    if gate and Hi is not None:
                        return Hi, "verified"
                if H is None and OPTS.get("substrate") and dom in ("nat", "list"):   # AR49: no solution form given
                    import l3substrate as QS
                    PHASE[0] = "invent"
                    left = max(0.5, (TASK_CPU or 24) - r["cpu"] - (time.process_time() - t0) - 1.0)
                    q_in = obs.queries
                    exq = QS.experience(lib) if OPTS.get("experience") else None     # AR50
                    Hq, qinfo = QS.discover(obs, left, dom, SS.larger, exq)
                    PHASE[0] = "discover"
                    r["invention"] = dict(qinfo, mode="substrate", found=Hq is not None, q_in=q_in, q_out=obs.queries)
                    if Hq is not None:
                        return Hq, "verified"
                return H, st
            if OPTS.get("adaptive"):                       # AR3 d: fit-only discovery first; queries only if it finds nothing
                PHASE[0] = "discover0"
                H = discover(obs, lib, r)
                PHASE[0] = "discover"
                if H is None:
                    H = discover(obs, lib, r)
            else:
                H = discover(obs, lib, r)
            st = None
            if H is not None:
                H, st = verify(H, obs, lib, r)
            if OPTS.get("triggers"):
                return triggered(H, st)
            if H is None and REVISE:
                PHASE[0] = "revise"
                H2 = revise(tid, obs, r)
                if H2 is not None:
                    return H2, "verified"
                return None, r.get("status")
            return H, st
        def triggered(H, st):
            """AR3 e (design chat table): refuted dependence -> audit + targeted revision; memory-dependent UNKNOWN ->
            relevance review without that memory (no verdict on the memory); unsolved -> revision of all knowledge"""
            if st == "verified":
                return H, st
            audited = list(dict.fromkeys(a["memory"] for a in r.get("audit", [])))
            if REVISE and audited:
                PHASE[0] = "revise"
                H2 = revise(tid, obs, r, keys=set(audited))
                PHASE[0] = "discover"
                if H2 is not None:
                    return H2, "verified"
            dep = _deps(H, lib) if H is not None else []
            if dep and st in ("unresolved", "hypothesis"):
                lib2 = [(k, v) for k, v in lib if k not in dep]
                H3 = discover(obs, lib2, r)
                st3 = None
                if H3 is not None:
                    H3, st3 = verify(H3, obs, lib2, r)
                r["relevance_review"] = {"without": dep, "outcome": st3, "form": (H3 or {}).get("form")}
                if H3 is not None and st3 == "verified":
                    return H3, st3
            if H is None and REVISE:
                PHASE[0] = "revise"
                H2 = revise(tid, obs, r)
                if H2 is not None:
                    return H2, "verified"
                return None, r.get("status")
            return H, st
        got = _budgeted(r, run)
        r["cpu"] = round(r["cpu"] + time.process_time() - t0, 2); r["queries"] += obs.queries - q0
        _task_end(r)
        H, st = got if got else (None, None)
        if H is not None and OPTS.get("gate"):     # AR25 B: the single adoption point for every path
            H, st = _gate(H, st, obs, r)
        if H is not None and OPTS.get("discriminate") and st not in ("unresolved", "hypothesis") and dom in ("nat", "list"):   # AR52 (AR53: domain guard)
            import l3substrate as QS
            PHASE[0] = "verify"
            qd = obs.queries
            H, r["discrimination"] = QS.discriminate(H, obs, dom, SS.larger)
            PHASE[0] = "discover"
            r["queries"] += obs.queries - qd
            if H is None:
                st = None; r["status"] = "UNKNOWN(" + r["discrimination"].get("outcome", "abstain") + ")"
        if H is not None and st in ("unresolved", "hypothesis"):
            r["status"] = "UNKNOWN(unresolved rivals)" if st == "unresolved" else "UNKNOWN(hypothesis)"; r["hypothesis"] = H
        if H is not None:
            solved[tid] = H
            if st not in ("unresolved", "hypothesis"):
                _strategy_add(H)
                r.update(spec=H, stage="revision" if r.get("revision") else "1")
            units[tid] = r["unit"] = make_unit_ar2(dom, H, obs, units)
            if OPTS.get("epistemic_labels"):          # AR15 fix: an unconfirmed law enters memory labelled as a hypothesis
                r["unit"]["epistemic"] = "HYPOTHESIS" if st in ("unresolved", "hypothesis") else "VERIFIED"
                r["unit"]["depends_on"] = sorted(AR.refs(H))
            if st in ("unresolved", "hypothesis"):
                r["unit"]["unresolved_rivals"] = True
            r["unit"]["evidence"] = r.get("evidence")
    inv_log["calls"] = dict(AR.CALLS, neighbours=C14.NEIGHBOUR_CALLS[0])
    out_lib = [{"id": k, "spec": v, **({"unit": units[k]} if k in units else {})} for k, v in solved.items() if k not in lib_keys]
    if STRUCT_OUT:                                  # AR22 fix: export the latest structure state (e.g. automorphisms computed later)
        import l3struct as LS
        for e in STRUCT_OUT:
            d = e["spec"].get("dom")
            if d in LS.CACHE:
                e["spec"] = LS.export(d)
    out_lib += [e for e in STRUCT_OUT if e["id"] not in {x["id"] for x in out_lib}]   # AR21: structure knowledge
    if OPTS.get("quarantine_hyp"):                    # AR15 fix variant: unconfirmed laws do not enter memory at all
        out_lib = [e for e in out_lib if (e.get("unit") or {}).get("epistemic") != "HYPOTHESIS"]
    return res, out_lib + extra_out, inv_log


def _deps(spec, lib):
    s = json.dumps(spec, default=str)
    return [k for k, _ in lib if f'"{k}"' in s]


def _audit(H, lib, r, x):
    """AR3 e: a refuted hypothesis that depends on memories -> dependency audit entry (not a verdict on the memory)"""
    for k in _deps(H, lib):
        r.setdefault("audit", []).append({"memory": k, "hypothesis": H.get("form"), "cx": repr(x)})


def _task_start(opts):
    PHASE[0] = "discover"; QBY.clear()
    K11.SHADOW = {}; K11.REUSE = {} if opts.get("reuse") else None; K11.LEVELLOG = []
    on = bool(opts.get("streams"))
    X.STREAMS, X.LISTS, X.A.MODEL_MEMO = ({} if on else None), ({} if on else None), ({} if on else None)
    X.GOAL = bool(opts.get("goal"))                         # AR5 E-B
    X.A.LAWEV = {} if opts.get("lawmemo") else None         # AR5 E-C
    global C2FAIL
    C2FAIL = {} if opts.get("fail_memo") else None           # AR6: monotone failure memory (C2 concepts, K constants)
    Z.KCACHE = {} if opts.get("fail_memo") else None
    Z.CONST_SEMANTIC = bool(opts.get("const_semantic"))
    X.GUARD_LAZY = bool(opts.get("guard_lazy"))
    SS.CERTS.clear(); SS.ABSENCE_CERT = bool(opts.get("absence_cert"))   # AR14 A: certificates live within one task
    Z.K_SCREEN = bool(opts.get("k_screen"))                  # AR9 A-H1             # AR8 D: guards built only for branch pairs that need them


def _task_end(r):
    lv = K11.LEVELLOG or []
    fam = {}
    for name, k, found, cpu, complete, redundant, skipped in lv:
        f = name.split("[")[0]
        a = fam.setdefault(f, [0, 0.0, 0.0, 0])
        a[0] += 1; a[1] += cpu; a[2] += cpu if redundant else 0.0; a[3] += skipped
    r["queries_by_phase"] = dict(QBY)
    r["streams"] = {"hit": X.SSTAT[0], "new": X.SSTAT[1], "n": len(X.STREAMS or {}), "models": len(X.A.MODEL_MEMO or {})}
    X.SSTAT[0] = X.SSTAT[1] = 0
    if OPTS.get("debug"):
        r["levellog"] = lv
    r["levels"] = {"n": len(lv), "cpu": round(sum(e[3] for e in lv), 3), "redundant_cpu": round(sum(e[3] for e in lv if e[5]), 3),
                   "skipped": sum(e[6] for e in lv), "by_family": {f: [a[0], round(a[1], 3), round(a[2], 3), a[3]] for f, a in fam.items()}}


def make_unit_ar2(dom, spec, obs, units):
    ds = SC13.scope(spec) if dom == "nat" else None
    u = C14.unit(spec, obs, None, "ar2", units, ds)
    u["evidence_points"] = [[x, y] for x, y in obs.all[:AR.NEVID]]
    return u


def criticised(dom, obs, r, search, units=None):
    """SR14: every adopted law is criticised; a counterexample joins the observations and the search runs again
    (at most MAXRE times). Without CRIT this is the search itself."""
    spec = search()
    if not CRIT:
        return spec, None
    crit = None
    for k in range(MAXRE + 1):
        if spec is None:
            return None, crit
        crit = (AR.rivals_critique(spec, obs, dom, KNOWLEDGE[0](), cap=QUERY_CAP) if RIVAL else
                C18.critique_ends(spec, obs, dom, units, both=ENDS2) if (ENDS1 or ENDS2) else
                C17.critique_priced(spec, obs, dom, units, BUDGET) if PRICED else
                C16.critique_std(spec, obs, dom, units) if STD else C16.critique_rand(spec, obs, dom, units) if RAND
                else C15.critique(spec, obs, dom, units) if ADAPT else C14.critique(spec, obs, dom))
        r.setdefault("critique", []).append({"law": spec, "refuted": crit["refuted"], "cx": repr(crit["cx"]), "state": crit.get("state"),
                                            "neighbours": crit["neighbours_consistent"], "points": crit["points"],
                                            "queries": crit["queries"], "cpu": crit["cpu"]})
        r["critique_cpu"] = round(r.get("critique_cpu", 0) + crit["cpu"], 3)
        if not crit["refuted"]:
            return spec, crit
        obs.all.append((crit["cx"], obs.y(crit["cx"])))
        if k == MAXRE:
            return None, crit
        spec = search()
    return None, crit


LIB_UNITS = {}


BOOT_CPU = time.process_time()     # AR30: interpreter start + imports, before any request


def main():
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (2 * 2 ** 30, 2 * 2 ** 30))      # same 2 GiB limit as SR8
    sys.addaudithook(_hook)
    req = json.loads(sys.stdin.readline())
    t0 = time.process_time()
    if req.get("kind") == "relation-c2":
        pub = req["public"]
        given = {dec(x): dec(y) for x, y in pub["all"]}
        res, lib, _ = session("rel", [{"id": "t0", "fit": pub["fit"]}], [], lambda tid, v: given.get(v))
        spec = res["t0"]["spec"]
        send(["result", {"candidate": spec, "status": "CANDIDATE" if spec else "UNKNOWN", "record": res["t0"],
                         "denied_access": len(DENIED), "cpu": round(time.process_time() - t0, 2)}])
        return
    if req.get("kind") == "consolidate":              # AR51: improving acquired laws between generations
        pub = req["public"]
        OPTS.update(pub.get("ar3") or {})
        dom = pub["domain"]
        loop3.set_dom(dom)
        import l3substrate as QS
        out, log = [], []
        for e in pub.get("library", []):
            sp = e.get("spec") or {}
            if sp.get("form") != "SELF" or sp.get("consolidated"):
                out.append(e); continue
            t1 = time.process_time()
            try:
                cand, info = QS.improve(S7._norm(sp), dom, SS.larger, OPTS.get("consolidate_cpu", 4.0))
            except Exception as ex:                     # a failed attempt leaves the law as it was
                cand, info = None, {"error": repr(ex)[:200]}
            info["id"] = e.get("id"); info["cpu_law"] = round(time.process_time() - t1, 3)
            log.append(info)
            if cand is not None:
                cand["consolidated"] = True
                out.append(dict(e, spec=cand, unit=dict(e.get("unit") or {}, improves=e.get("id"))))
            else:
                out.append(dict(e, spec=dict(sp, consolidated=True)))
        send(["result", {"library": out, "log": log, "cpu": round(time.process_time() - t0, 3)}])
        return
    if req.get("kind") == "law-session":
        pub = req["public"]
        global BUDGET, QUERY_CAP, TASK_CPU
        BUDGET = C17.Budget(pub.get("price", 0.0))
        QUERY_CAP, TASK_CPU = pub.get("query_cap"), pub.get("task_cpu")
        CAP0[0] = QUERY_CAP
        OPTS.update(pub.get("ar3") or {})
        TARGET_OBS[:] = pub.get("target_obs") or []
        FOREIGN[:] = pub.get("foreign") or []          # AR48: laws the engine returned in another domain (transfer source)
        STRATEGY.clear(); STRATEGY.update(pub.get("strategy") or {}); STRATEGY_DELTA.clear()
        AR.LC_RIPPLE = OPTS.get("lc_ripple", True)

        def ask(tid, v):
            send(["observe", tid, enc(v)])
            return dec(json.loads(sys.stdin.readline()))
        LIB_UNITS.update({f"lib:{e['id']}": e["unit"] for e in pub.get("library", []) if e.get("unit")})
        prof = None
        if os.environ.get("AR30_PROF"):            # diagnosis only (AR30): where a session's CPU goes
            import cProfile
            prof = cProfile.Profile(); prof.enable()
        res, lib, inv = session(pub["domain"], pub["tasks"], pub.get("library", []), ask)
        prof_out = None
        if prof is not None:
            import pstats
            prof.disable(); st = pstats.Stats(prof).stats
            prof_out = [[f"{os.path.basename(k[0])}:{k[2]}", v[1], round(v[2], 5), round(v[3], 5)] for k, v in st.items() if v[3] >= 0.002]
        send(["result", {"records": res, "library": lib, "invention": inv, "denied_access": len(DENIED), "profile": prof_out,
                         "boot_cpu": round(BOOT_CPU, 3),
                         "strategy_delta": dict(STRATEGY_DELTA), "strategy_in": pub.get("strategy") or {},
                         "budget": {"price": BUDGET.price, "hist": {f"{a}|{k}": v for (a, k), v in BUDGET.hist.items()},
                                    "c_cost": BUDGET.cost["c"]},
                         "cpu": round(time.process_time() - t0, 2)}])
        return
    send(["result", {"status": "UNKNOWN", "reason": "unsupported request", "denied_access": len(DENIED)}])


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[2] == "--boundary-test":
        sys.addaudithook(_hook)
        checks = {}
        for name, act in (("read_results", lambda: open(os.path.join(HERE, "results/L3/FAMILY_MANIFEST.json")).read()),
                          ("reference_function", lambda: S.FAMILIES["nat"]),
                          ("task_generator", lambda: S.make_task(None, None, "x")),
                          ("socket", lambda: __import__("socket").socket()),
                          ("subprocess", lambda: __import__("subprocess").run(["true"]))):
            try:
                act(); checks[name] = "ALLOWED"
            except PermissionError:
                checks[name] = "BLOCKED"
        send(checks)
    else:
        main()
