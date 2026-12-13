"""L3-SR12 (contract results/L3/L3_SR12_CONTRACT.md, 7a40d207): knowledge selection by goal constraints.
Each acquired law G is classified before any enumeration:
  proven incompatible  G undefined on an observation (C1[G] cannot reproduce it)         -> excluded
  proven duplicate     G equal to an earlier concept on every observation (same candidates) -> excluded
  likely               some t(u, r) of size <= 1 containing r matches the target on 12 fit points -> searched with
                       the operator families from the start (SR11)
  uncertain            otherwise -> C: searched after the operator and likely families while its bound can still
                       beat the best; D: not searched (budget 0); an unsolved task is then UNKNOWN(knowledge deferred)"""
import time
import l3s5_axiom as X, l3s7_axiom as S7, l3s8_axiom as E8, l3s11_axiom as K11

NSCREEN = 12


def _has_r(t):
    return t == "r" or (isinstance(t, tuple) and any(_has_r(a) for a in t[1:]))


def classify(obs, library):
    xs_all = [x for x, _ in obs.all]
    Q = E8.spread([x for x, _ in obs.fit], NSCREEN)
    yQ = [obs.y(q) for q in Q]
    seen, cls = set(), {}
    for key, cs in library:
        z = S7.predictor(cs)
        try:
            r = tuple(z(x) for x in xs_all)
        except Exception:
            r = (None,)
        if any(v is None for v in r):
            cls[key] = "incompatible"; continue
        if r in seen:
            cls[key] = "duplicate"; continue
        seen.add(r)
        rq = [z(q) for q in Q]
        hit = False
        for t, s, v in X.enum_terms([("u", tuple(Q)), ("r", tuple(rq))], lambda t, i: X.ev_xr(t, Q[i], rq[i]), 1):
            if list(v) == yQ and _has_r(t):
                hit = True; break
        cls[key] = "likely" if hit else "uncertain"
    return cls


def stage1(obs, dom, library, stats, mode, operators=True):
    t0 = time.process_time()
    cls = classify(obs, library)
    stats["select_cpu"] = round(stats.get("select_cpu", 0) + time.process_time() - t0, 3)
    stats["classes"] = {c: sum(1 for v in cls.values() if v == c) for c in ("incompatible", "duplicate", "likely", "uncertain")}
    likely = [(k, cs) for k, cs in library if cls[k] == "likely"]
    uncertain = [(k, cs) for k, cs in library if cls[k] == "uncertain"]
    n = len(library)
    spec, log = K11.stage1(obs, dom, likely, stats, operators=operators, nlib=n)
    if (mode == "C" or (mode == "L" and spec is None)) and uncertain:       # AR1 L: uncertain = deferred, not excluded
        best = (spec, S7.LT(spec, max(2, n)) if spec else None)
        spec2, log2 = K11.stage1(obs, dom, uncertain, stats, operators=False, init=best if spec else None, nlib=n)
        log += [["deferred"] + l for l in log2]
        if spec2 is not None:
            spec = spec2
    deferred = len(uncertain) if mode == "D" else 0
    return spec, log, deferred
