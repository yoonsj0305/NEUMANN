"""AR17 (contract results/L3/L3_AR17_CONTRACT.md).

P0  rules from rules: a stored rule R = (g, c, pi, decomposition) and a stored law L give R_L = (g, L.c, pi, same
    decomposition) when the premise P(L, c): L(c(u,v)) = L(c(L u, L v)) holds on the range of R (derived by substitution
    of F = L.H into R's schema). Derived rules are library entries (deps = {R, L}) and can be derived from again.
P1  observation selection from structure (undetermined base points, then a distinguishing input) vs RANDOM vs QBC.
Rows are checkpointed. Usage: python3 l3ar17.py P0 | P1 | integrity"""
import json, os, random, sys, time
import loop2, loop3
import l3s5_axiom as X, l3s7_axiom as S7, l3ar_axiom as AR
import l3ar15_construct as C
import l3ar16 as A16

C.R2 = True
OUT = "results/L3/ar17"
SYM = C.SYM
CPU = time.process_time


# ------------------------------------------------------------------ knowledge entries and their executable meaning
def law_fn(sp):
    return S7.predictor(sp)


def rule_parts(sp):
    """(rule spec, law spec) of a derived rule's deps, or (None, None) for a base rule"""
    deps = sp.get("deps") or {}
    r = next((v for v in deps.values() if v.get("form") == "RULE"), None)
    l = next((v for v in deps.values() if v.get("form") != "RULE"), None)
    return r, l


def comb_fn(sp):
    """the combiner of a rule: a binary operation, or law . (combiner of the rule it was derived from)"""
    if sp.get("op"):
        return loop2.BINARY[sp["op"]]
    r, l = rule_parts(sp)
    c, L = comb_fn(r), law_fn(l)
    return lambda u, v: (lambda w: None if w is None else L(w))(C.ap(c, u, v))


def range_post(sp):
    """values of a rule's functions lie in the range of its last law (base rules: anything)"""
    if sp.get("op"):
        return lambda u: u
    r, l = rule_parts(sp)
    return law_fn(l)


def depth(sp):
    if sp.get("op"):
        return 0
    return 1 + depth(rule_parts(sp)[0])


def rule_dec(sp):
    return {"h": A16._t(sp["dec"][0]), "t": A16._t(sp["dec"][1]), "base": [tuple(b) for b in sp.get("base", [])]}


def predictor(spec):
    """RULE: its combiner on a pair (its own evidence); CONS: the construction under its rule; else S7's"""
    if isinstance(spec, dict) and spec.get("form") == "RULE":
        c = comb_fn(spec)
        return lambda x: C.ap(c, A16._v(x[0]), A16._v(x[1]))
    if isinstance(spec, dict) and spec.get("form") == "CONS":
        (n, rs), = spec["deps"].items()
        loop3.set_dom(rs["dom"])
        K = C.Construction(rs["dom"], (rs["g"], "cat", rs["pi"]), rule_dec(rs))
        A = {A16._v(k): A16._v(v) for k, v in spec["A"]}
        c = comb_fn(rs)
        return lambda x: K.value(A16._v(x), A, c)
    return _pred(spec)


_pred = S7.predictor


def pairs_from(sampler, post, n, seed):
    r = random.Random(seed)
    out = []
    for _ in range(n * 3):
        u, v = post(sampler(r)), post(sampler(r))
        if u is not None and v is not None:
            out.append((u, v))
        if len(out) >= n:
            break
    return out


def list_sample(r):
    return tuple(r.choice(SYM) for _ in range(r.randrange(1, 10)))


def premise(rule_sp, law_sp, cache):
    """P(L, c) on 300 pairs from the range of the rule (OBSERVED / REFUTED with a counterexample)"""
    key = (json.dumps(rule_sp, sort_keys=True, default=str), json.dumps(law_sp, sort_keys=True, default=str))
    if key in cache:
        return cache[key]
    c, L, post = comb_fn(rule_sp), law_fn(law_sp), range_post(rule_sp)
    n, ok, cx = 0, True, None
    for u, v in pairs_from(list_sample, post, 300, "AR17-premise"):
        a = C.ap(c, u, v)
        Lu, Lv = L(u), L(v)
        if a is None or Lu is None or Lv is None:
            continue
        b = C.ap(c, Lu, Lv)
        if b is None:
            continue
        n += 1
        if L(a) != L(b):
            ok, cx = False, (u, v); break
    res = (ok and n >= 100, n, cx)
    cache[key] = res
    return res


def derived_spec(rule_e, law_e):
    rs = rule_e["spec"]
    return {"form": "RULE", "dom": rs["dom"], "g": rs["g"], "pi": rs["pi"], "dec": rs["dec"], "base": rs.get("base", []),
            "deps": {"lib:lib:" + rule_e["id"]: rs, "lib:lib:" + law_e["id"]: law_e["spec"]}}


def rule_evidence(sp, seed):
    c, post = comb_fn(sp), range_post(sp)
    return [[(u, v), C.ap(c, u, v)] for u, v in pairs_from(list_sample, lambda u: u, 20, seed)]


# ------------------------------------------------------------------ DERIVE with combiner functions
def derive2(rules, fit, ask, probes, st):
    """rules: [(entry, spec)] -> observe undetermined base points, construct, keep consistent, distinguish, answer"""
    loop3.set_dom("list")
    obs = dict(fit)
    cands = []
    for e, sp in rules:
        dec = rule_dec(sp)
        K = C.Construction("list", (sp["g"], "cat", sp["pi"]), dec)
        base = set(dec["base"])
        ok = True
        for x in [x for x, _ in fit] + list(probes):
            bs = K.base_of(x)
            if bs is None:
                ok = False; break
            base |= bs
        if ok and len(base) <= 16:
            cands.append((e, sp, K, sorted(base, key=repr), comb_fn(sp)))
    for b in sorted({b for c in cands for b in c[3]}, key=repr):
        if b not in obs:
            obs[b] = ask(b); st["queries"] += 1
    alive = []
    for e, sp, K, base, c in cands:
        A = {b: obs[b] for b in base}
        if any(v is None for v in A.values()):
            continue
        f = (lambda x, K=K, A=A, c=c: K.value(x, A, c))
        if all(f(x) == y for x, y in obs.items()):
            alive.append((f, e, sp, A))
    while len(alive) > 1:
        pv = [tuple(a[0](p) for p in probes) for a in alive]
        if len(set(pv)) == 1:
            break
        i = next(j for j in range(len(probes)) if len({v[j] for v in pv}) > 1)
        obs[probes[i]] = ask(probes[i]); st["queries"] += 1
        alive = [a for a in alive if a[0](probes[i]) == obs[probes[i]]]
    st["obs"] = list(obs.items()); st["cands"] = st.get("cands", 0) + len(cands)
    if not alive:
        return None, None, None
    f, e, sp, A = alive[0]
    if not A16.complete_on(f, probes):
        return None, None, None
    return f, (e, sp), A


# ------------------------------------------------------------------ tasks
LAW_TERMS = [("sort", "x"), ("dedup", "x"), ("head", "x"), ("last", "x"), ("rev", "x"), ("evens", "x"), ("rotl", "x"),
             ("sort", ("dedup", "x"))]


def hom_task(r, anti):
    G = {a: tuple(r.choice(SYM) for _ in range(r.randrange(1, 4))) for a in SYM}
    if anti:
        return (lambda x: tuple(v for a in reversed(x) for v in G[a])), ("ANTI", G)
    return (lambda x: tuple(v for a in x for v in G[a])), ("HOM", G)


def gen_tasks(gen):
    loop3.set_dom("list")
    r = random.Random(f"AR17-P0/{gen}")
    T = []
    U = loop2.UNARY
    if gen == 1:
        for anti in (False, True):
            for _ in range(3):
                f, d = hom_task(r, anti); T.append({"kind": d[0], "f": f, "desc": repr(d[1]), "nfit": 3})
        for t in LAW_TERMS:
            T.append({"kind": "LAW", "f": (lambda t: (lambda x: C.safe(t, x)))(t), "desc": repr(t), "nfit": 16})
        return T
    if gen == 2:
        posts = [("sort",), ("dedup",), ("head",), ("last",)] * 2
    else:
        posts = [("sort",), ("dedup",), ("head",), ("last",), ("head", "sort"), ("last", "sort"), ("head", "sort"), ("last", "sort")]
    for post in posts:
        f0, d = hom_task(r, r.random() < 0.5)
        f = (lambda f0, post: (lambda x: _post(post, f0(x))))(f0, post)
        T.append({"kind": "COMP", "f": f, "desc": f"{'.'.join(post)} . {d[0]} {d[1]}", "nfit": 3, "post": post})
    for anti in (False, False, True, True):
        f, d = hom_task(r, anti); T.append({"kind": d[0], "f": f, "desc": repr(d[1]), "nfit": 3})
    others = C.tasks_for("list", random.Random(f"AR17-P0-non/{gen}"))
    for t in [t for t in others if t["kind"] == "LIST-NON"][:4]:
        T.append({"kind": "NON", "f": t["f"], "desc": t["desc"], "nfit": 3})
    return T


def _post(post, v):
    for op in reversed(post):
        if v is None:
            return None
        v = C.ap(loop2.UNARY[op], v)
    return v


# ------------------------------------------------------------------ P0
ARMS = {"DERIV": dict(derive=True, prem=True, ablate=False), "NODERIV": dict(derive=False, prem=True, ablate=False),
        "ABLATE": dict(derive=True, prem=True, ablate="all"), "REDERIV": dict(derive=True, prem=True, ablate="rules"),
        "NOPREM": dict(derive=True, prem=False, ablate=False), "COMBENUM": dict(derive="enum", prem=False, ablate=False)}


def run_P0():
    S7.predictor = predictor
    p = os.path.join(OUT, "P0_rows.jsonl")             # not resumable (the library lives in memory): an earlier partial
    if os.path.exists(p):                                # file is kept under a new name and the run starts over
        n = 1
        while os.path.exists(p.replace(".jsonl", f"_interrupted{n}.jsonl")):
            n += 1
        os.rename(p, p.replace(".jsonl", f"_interrupted{n}.jsonl"))
    done = {}
    probes = C.inputs("list", random.Random("AR17-P0-probe"), 200)
    for arm, cfg in ARMS.items():
        lib, pcache = [], {}
        src_S = None
        for gen in (1, 2, 3):
            allow = cfg["derive"]
            if gen == 3 and cfg["ablate"]:
                lib = [e for e in lib if not (e["spec"].get("form") == "RULE" and depth(e["spec"]) > 0)]
                if cfg["ablate"] == "all":
                    allow = False
            hidden = C.inputs("list", random.Random(f"AR17-P0-hidden/{gen}"), 40)
            for i, Tk in enumerate(gen_tasks(gen)):
                key = f"{arm}/{gen}/{i}"
                loop3.set_dom("list")
                rr = random.Random(f"AR17-P0-fit/{gen}/{i}")
                fit = [(x, Tk["f"](x)) for x in C.inputs("list", rr, Tk["nfit"])]
                hy = [Tk["f"](x) for x in hidden]
                good = lambda F: F is not None and all(F(x) == y for x, y in zip(hidden, hy))
                st = {"queries": 0, "obs": list(fit)}
                row = {"key": key, "arm": arm, "gen": gen, "i": i, "kind": Tk["kind"], "desc": Tk["desc"][:90]}
                t0 = CPU(); F = used = None; how = None; ncand_derived = 0; c_src = 0.0
                rules = [(e, e["spec"]) for e in lib if e["spec"].get("form") == "RULE"]
                if rules:
                    F, used, A = derive2(rules, fit, Tk["f"], probes, st)
                    how = "stored rule" if F else None
                if F is None and src_S is None:          # source pipeline (once per arm): base rules
                    tsrc = CPU(); S, _, _ = A16.acquire_source(); c_src = CPU() - tsrc
                    src_S = S
                    for sc in S["list"]:
                        dec = C.decompositions("list", sc[0])
                        if dec is None or sc[1] != "cat":
                            continue
                        sp = {"form": "RULE", "dom": "list", "g": sc[0], "op": sc[1], "pi": sc[2], "dec": [dec["h"], dec["t"]],
                              "base": [list(b) for b in dec["base"]]}
                        rid = f"rule_{sc[0]}_{sc[1]}_{sc[2]}"   # ids carry no ":" (lib:lib:<id> convention)
                        lib.append({"id": rid, "spec": sp, "unit": {"status": "OBSERVED", "evidence_points": rule_evidence(sp, rid)}})
                    rules = [(e, e["spec"]) for e in lib if e["spec"].get("form") == "RULE"]
                    F, used, A = derive2(rules, fit, Tk["f"], probes, st)
                    how = "base rule (source)" if F else None
                if F is None and allow:                  # derive new rules from stored rules x stored laws
                    laws = [e for e in lib if e["spec"].get("form") == "L2"]
                    cand = []
                    if allow == "enum":                  # COMBENUM: every post . binary combiner, no premise, not stored
                        base_r = [e for e in lib if e["spec"].get("form") == "RULE" and depth(e["spec"]) == 0]
                        posts = [{"form": "L2", "t": repr((u, "x")), "size": 1} for u in loop2.UNARY] + [e["spec"] for e in laws]
                        for br in base_r:
                            for b in loop2.BINARY:
                                for ps in posts:
                                    rs = dict(br["spec"], op=b)
                                    cand.append((None, {"form": "RULE", "dom": "list", "g": rs["g"], "pi": rs["pi"], "dec": rs["dec"],
                                                        "base": rs["base"], "deps": {"lib:lib:b": rs, "lib:lib:p": ps}}))
                    else:
                        for re_ in [e for e in lib if e["spec"].get("form") == "RULE"]:
                            for le in laws:
                                if cfg["prem"]:
                                    ok, n, cx = premise(re_["spec"], le["spec"], pcache)
                                    if not ok:
                                        continue
                                sp = derived_spec(re_, le)
                                rid = f"{re_['id']}|{le['id']}"
                                if any(e["id"] == rid for e in lib):
                                    continue
                                cand.append(({"id": rid}, sp))
                    ncand_derived = len(cand)
                    if cand:
                        F, used, A = derive2(cand, fit, Tk["f"], probes, st)
                        if F is not None:
                            how = "derived now"
                            if allow is True:            # store the derived rule (knowledge), with its own evidence
                                e, sp = used
                                ent = {"id": e["id"], "spec": sp, "unit": {"status": "OBSERVED", "premise": "P(L,c) OBSERVED" if cfg["prem"] else "none",
                                                                           "evidence_points": rule_evidence(sp, e["id"]), "evidence_tasks": [key]}}
                                lib.append(ent); used = (ent, sp)
                cpu = CPU() - t0
                if F is not None:
                    e, sp = used
                    row.update(correct=good(F), answered=True, constructed=True, how=how, rule=(e or {}).get("id"),
                               rule_depth=depth(sp))
                    if e is not None and e.get("unit") is not None:
                        e["unit"].setdefault("evidence_tasks", []).append(key)
                        lib.append({"id": f"cons_{key}", "spec": {"form": "CONS", "deps": {"lib:lib:" + e["id"]: sp},
                                                                  "A": [[repr(k), v] for k, v in A.items()]},
                                    "unit": {"evidence_points": [[x, y] for x, y in fit]}})
                else:
                    tn = CPU(); n = A16.first_l2(st["obs"]); cpu += CPU() - tn
                    row.update(correct=good(A16.l2_fn(n)), answered=n is not None, constructed=False, how="L2")
                    if n is not None:                    # solved laws enter the library (C10 behaviour)
                        lib.append({"id": f"law_{key}", "spec": {"form": "L2", "t": repr(n), "size": C.tsize(n)},
                                    "unit": {"evidence_points": [[x, y] for x, y in st["obs"]]}})
                row.update(queries=st["queries"], cpu=round(cpu, 4), c_src=round(c_src, 3), n_derived_candidates=ncand_derived,
                           lib_rules=sum(1 for e in lib if e["spec"].get("form") == "RULE"),
                           lib_derived=sum(1 for e in lib if e["spec"].get("form") == "RULE" and depth(e["spec"]) > 0))
                put = A16.put
                put(p, row)
                print(key, Tk["kind"], Tk["desc"][:28], int(row["correct"]), row["how"], row.get("rule_depth"), "q", st["queries"],
                      "cand", ncand_derived, round(cpu, 3), flush=True)
        if arm == "DERIV":
            json.dump(lib, open(os.path.join(OUT, "DERIV_library.json"), "w"), default=str)
            _LIB["DERIV"] = lib
    S7.predictor = _pred


_LIB = {}


def _ck(name):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name)
    done = {}
    if os.path.exists(p):
        for line in open(p):
            x = json.loads(line); done[x["key"]] = x
    return p, done


# ------------------------------------------------------------------ integrity (same ingest over laws, rules, constructions)
def run_integrity():
    S7.predictor = predictor
    if "DERIV" not in _LIB:
        raise SystemExit("run P0 first in this process (the DERIV library holds live tuples)")
    lib = _LIB["DERIV"]
    sort_law = next(e for e in lib if e["spec"].get("form") == "L2" and e["spec"]["t"] == repr(("sort", "x")))
    res = {}
    for kind, new_t in (("equivalent", ("sort", ("sort", "x"))), ("breaking", ("rev", "x"))):
        rev = {"id": sort_law["id"] + ".rev", "spec": {"form": "L2", "t": repr(new_t), "size": 2},
               "unit": {"revises": "lib:" + sort_law["id"], "revision_kind": "error", "evidence_points": sort_law["unit"]["evidence_points"]}}
        L = lib + [rev]
        AR.RIPPLE_RECURSIVE = True
        out, log = AR.ingest(L)
        AR.RIPPLE_RECURSIVE = False
        kept = {e["id"]: e for e in out}
        dep = [e for e in lib if sort_law["id"] in AR.refs(e["spec"])]
        mismatch = over = 0
        for e in dep:
            k = kept.get(e["id"])
            new_sp = AR.rebuild(e["spec"], {sort_law["id"]: (rev["id"], rev["spec"])})
            pr = S7.predictor(new_sp)
            truth = all(AR._safe(pr, x) == y for x, y in AR.evidence(e["unit"]))
            sub = AR.refs(e["spec"]) - {sort_law["id"]}
            truth = truth and all(kept.get(d) is not None or not any(x["id"] == d for x in lib) for d in sub)
            if k is None:
                over += truth
            else:
                mismatch += (sort_law["id"] in AR.refs(k["spec"])) or not truth
        others = [e for e in lib if e["id"] != sort_law["id"] and sort_law["id"] not in AR.refs(e["spec"])]
        lost_others = sum(1 for e in others if e["id"] not in kept)
        res[kind] = {"dependents": len(dep), "kept": sum(1 for e in dep if e["id"] in kept), "mismatch": mismatch,
                     "over_invalidated": over, "unrelated_lost": lost_others,
                     "log": {a: sum(1 for l in log if l[0] == a) for a in ("superseded", "relinked", "invalidated")}}
    json.dump(res, open(os.path.join(OUT, "integrity.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))
    S7.predictor = _pred


# ------------------------------------------------------------------ P1
WEIGHTS = (0.5, 0.3, 0.15, 0.05)


def skew_list(r):
    return tuple(r.choices(SYM, WEIGHTS)[0] for _ in range(r.randrange(1, 8)))


def solve_all(obs, rules, probes):
    """every (schema, solution) consistent with the observations; determined = complete on probes"""
    loop3.set_dom("list")
    out = []
    for sp, K, base in rules:
        sols = C.solve_placeholders(K, obs, base, limit=3)
        for A in sols:
            out.append((sp, K, A))
    return out


def run_P1():
    p, done = _ck("P1_rows.jsonl")
    loop3.set_dom("list")
    dec = C.decompositions("list", "cat")
    rules = []
    for pi in (0, 1):
        K = C.Construction("list", ("cat", "cat", pi), dec)
        rules.append(({"pi": pi}, K, None))
    r0 = random.Random("AR17-P1-pool")
    pool = [skew_list(r0) for _ in range(200)]
    Q = list(dict.fromkeys(pool + [(a,) for a in SYM] + [(a, b) for a in SYM for b in SYM]))
    probes = [skew_list(random.Random("AR17-P1-probe/%d" % i)) for i in range(200)]
    hidden = [skew_list(random.Random("AR17-P1-hidden/%d" % i)) for i in range(200)]
    cat = loop2.BINARY["cat"]
    T = []
    rt = random.Random("AR17-P1-tasks")
    for anti in (False, True):
        for _ in range(32):
            f, d = hom_task(rt, anti); T.append((d[0], f, repr(d[1])))
    BUD = (0, 1, 2, 3, 4, 6)
    for ti, (kind, f, desc) in enumerate(T):
        for pol in ("STRUCT", "RANDOM", "QBC"):
            key = f"{ti}/{pol}"
            if key in done:
                continue
            loop3.set_dom("list")
            ri = random.Random(f"AR17-P1-init/{ti}")
            obs = [(x, f(x)) for x in ri.sample(pool, 3)]
            rq = random.Random(f"AR17-P1-rand/{ti}")
            rc = random.Random(f"AR17-P1-qbc/{ti}")
            row = {"key": key, "task": ti, "kind": kind, "policy": pol, "by_budget": {}}
            sel_cpu = 0.0
            for k in range(0, max(BUD) + 1):
                if k in BUD:
                    row["by_budget"][k] = judge(obs, rules, dec, probes, hidden, f)
                if k == max(BUD):
                    break
                t0 = CPU()
                x = select(pol, obs, rules, dec, Q, probes, rq, rc)
                sel_cpu += CPU() - t0
                if x is None:
                    x = rq.choice(Q)
                obs.append((x, f(x)))
            row["select_cpu"] = round(sel_cpu, 4)
            A16.put(p, row)
            print(key, kind, {k: v["verdict"] for k, v in row["by_budget"].items()}, round(sel_cpu, 3), flush=True)


def candidates(obs, rules, dec, probes):
    out = []
    for sp, K, _ in rules:
        base = set(dec["base"])
        for x in [x for x, _ in obs] + probes:
            base |= K.base_of(x) or set()
        for A in C.solve_placeholders(K, obs, sorted(base, key=repr), limit=3):
            out.append((sp, K, A, sorted(base, key=repr)))
    return out


def judge(obs, rules, dec, probes, hidden, f):
    cat = loop2.BINARY["cat"]
    cs = candidates(obs, rules, dec, probes)
    full = [(sp, K, A) for sp, K, A, base in cs if all(b in A for b in base)]
    funcs = [(lambda x, K=K, A=A: K.value(x, A, cat)) for sp, K, A in full]
    funcs = [g for g in funcs if A16.complete_on(g, probes)]
    if not funcs or len({tuple(g(p) for p in probes) for g in funcs}) > 1 or len(full) != len(cs):
        return {"verdict": "UNKNOWN"}
    g = funcs[0]
    return {"verdict": "CORRECT" if all(g(x) == f(x) for x in hidden) else "WRONG"}


def select(pol, obs, rules, dec, Q, probes, rq, rc):
    seen = {x for x, _ in obs}
    cat = loop2.BINARY["cat"]
    if pol == "RANDOM":
        rest = [x for x in Q if x not in seen]
        return rq.choice(rest) if rest else None
    cs = candidates(obs, rules, dec, probes)
    if pol == "STRUCT":
        for sp, K, A, base in cs:                     # an undetermined base point of a consistent construction
            for b in base:
                if b not in A and b not in seen:
                    return b
        fs = [(lambda x, K=K, A=A: K.value(x, A, cat)) for sp, K, A, base in cs]
        for x in Q:                                   # then an input where consistent constructions disagree
            if x not in seen and len({g(x) for g in fs}) > 1:
                return x
        return None
    # QBC: committee of consistent constructions with undetermined base values filled at random
    committee = []
    for j in range(8):
        sp, K, A, base = cs[j % len(cs)] if cs else (None, None, None, None)
        if K is None:
            break
        B = dict(A)
        for b in base:
            if b not in B:
                B[b] = tuple(rc.choice(SYM) for _ in range(rc.randrange(1, 4)))
        committee.append(lambda x, K=K, B=B: K.value(x, B, cat))
    best, bx = 1, None
    for x in Q:
        if x in seen:
            continue
        d = len({g(x) for g in committee})
        if d > best:
            best, bx = d, x
    return bx


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if sys.argv[1] == "P0":
        run_P0(); run_integrity()
    elif sys.argv[1] == "P1":
        run_P1()
