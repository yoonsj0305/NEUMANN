"""AR16 (contract results/L3/L3_AR16_CONTRACT.md). Offline experiments on the AR15 r2 construction substrate.

  B  structure-derived observations (DERIVE) vs enumeration (ENUM), same-count random observations (RANDQ), search (NOKQ)
  A  construction rules as library knowledge across generations: NOMEM / MEM / MEM-SRC0 / SRC0-NOMEM / CORRUPT-REV /
     CORRUPT-NOREV; counterexample revisions through l3ar_axiom.ingest_recursive
  P1 one ingest over RULE -> CONS -> LC chains (rule revisions: equivalent / breaking), recursive vs one-level
  R  cost-transfer replication (AUTO / TONLY / NOK, lifecycle CPU incl. source acquisition)

Rows are checkpointed (one JSON line each) so a restart resumes. Usage: python3 l3ar16.py B|A|P1|R|summary"""
import json, os, random, sys, time
import loop2, loop3
import l3s5_axiom as X, l3s7_axiom as S7, l3ar_axiom as AR
import l3ar12_roles as R12, l3ar13_axioms as A13
import l3ar15_construct as C

C.R2 = True
OUT = "results/L3/ar16"
SYM = C.SYM
CPU = time.process_time


# ------------------------------------------------------------------ shared
def ck_rows(name):
    p = os.path.join(OUT, name)
    done = {}
    if os.path.exists(p):
        for line in open(p):
            x = json.loads(line); done[x["key"]] = x
    return p, done


def put(p, row):
    with open(p, "a") as fh:
        fh.write(json.dumps(row, default=str) + "\n")


def acquire_source():
    """source laws (L2 search), schemas observed on them, correspondences: the full acquisition, timed"""
    t0 = CPU()
    raw = {}
    for d in ("nat", "rel"):
        raw[d] = C.observe_schemas(d, C.source_laws(d), "AR15-A-schema/" + d)
    R12.score = A13.pscore
    P = {d: R12.properties(d)[0] for d in ("nat", "list", "rel")}
    L = {d: R12.literals(P[d]) for d in P}
    ops = {}
    for d in P:
        loop3.set_dom(d); ops[d] = (list(loop2.UNARY), list(loop2.BINARY))
    S = {}
    for t in ("nat", "list"):
        out = []
        for s in ("nat", "rel"):
            m = {b: b for b in ops[s][1]} if s == t else R12.best_map(L[s], L[t], *ops[s], *ops[t])[1]
            for (g, g2, pi) in raw[s]:
                if g in m and g2 in m and (m[g], m[g2], pi) not in out:
                    out.append((m[g], m[g2], pi))
        S[t] = out
    return S, ops, CPU() - t0


def first_l2(fit):
    return C.first_l2(fit, 4)


def l2_fn(t):
    return (lambda x: C.safe(t, x)) if t is not None else None


def complete_on(f, probes):
    return all(f(p) is not None for p in probes)


# ------------------------------------------------------------------ DERIVE: observe exactly the base points, construct
def derive(dom, pairs, fit, ask, probes, stats):
    """pairs: [(schema, dec)]. Returns (F, info). Queries: base points, then distinguishing probes. No value enumeration."""
    loop3.set_dom(dom)
    obs = dict(fit)
    cands = []
    for sc, dec in pairs:
        g, g2, pi = sc
        if g not in loop2.BINARY or g2 not in loop2.BINARY or dec is None:
            continue
        K = C.Construction(dom, tuple(sc), dec)
        base = set(dec["base"])
        ok = True
        for x in [x for x, _ in fit] + list(probes):
            bs = K.base_of(x)
            if bs is None:
                ok = False; break
            base |= bs
        if ok and len(base) <= 16:
            cands.append((tuple(sc), dec, K, sorted(base, key=repr)))
    need = sorted({b for c in cands for b in c[3]}, key=repr)
    for b in need:
        if b not in obs:
            obs[b] = ask(b); stats["queries"] += 1
    alive = []
    for sc, dec, K, base in cands:
        A = {b: obs[b] for b in base}
        if any(v is None for v in A.values()):
            continue
        G2 = loop2.BINARY[sc[1]]
        if any(C.ap(G2, *((A[b1], A[b2]) if sc[2] == 0 else (A[b2], A[b1]))) != A[b3] for b1, b2, b3 in C.closure_constraints(K, base)):
            continue
        stats["assignments"] += 1                    # one assignment per candidate, read from observations
        f = (lambda x, K=K, A=A, G2=G2: K.value(x, A, G2))
        if all(f(x) == y for x, y in obs.items()):
            alive.append((f, sc, dec, A))
    while len(alive) > 1:
        pv = [tuple(a[0](p) for p in probes) for a in alive]
        if len(set(pv)) == 1:
            break
        i = next(j for j in range(len(probes)) if len({v[j] for v in pv}) > 1)
        p = probes[i]
        obs[p] = ask(p); stats["queries"] += 1
        alive = [a for a in alive if a[0](p) == obs[p]]
    stats["obs"] = list(obs.items())
    if not alive:
        return None, {"why": "no consistent construction", "cands": len(cands)}
    f, sc, dec, A = alive[0]
    if not complete_on(f, probes):
        return None, {"why": "incomplete", "cands": len(cands)}
    return f, {"why": "constructed", "schema": list(sc), "dec": [repr(dec["h"]), repr(dec["t"])], "base_points": len(A),
               "A": [[repr(k), v] for k, v in A.items()], "n_alive": len(alive)}


# ------------------------------------------------------------------ B
def run_B():
    p, done = ck_rows("B_rows.jsonl")
    S, ops, src_cpu = acquire_source()
    for dom in ("nat", "list"):
        loop3.set_dom(dom); X.STREAMS = X.LISTS = None
        t0 = CPU()
        deccache = {g: C.decompositions(dom, g) for g in {s[0] for s in S[dom]}}
        dec_cpu = CPU() - t0
        paramcache = {}
        pairs = [(s, deccache.get(s[0])) for s in S[dom]]
        probes = C.inputs(dom, random.Random("AR16-B-probe/" + dom), 200)
        hidden = C.inputs(dom, random.Random("AR16-B-hidden/" + dom), 40)
        T = C.tasks_for(dom, random.Random("AR16-B/" + dom))
        put(p, {"key": f"meta/{dom}", "schemas": [list(s) for s in S[dom]], "dec_cpu": dec_cpu, "src_cpu": src_cpu,
                "decs": {g: (d and [repr(d["h"]), repr(d["t"]), len(d["base"])]) for g, d in deccache.items()}})
        for amb, nfit in (("low", 16), ("high", 3)):
            for i, Tk in enumerate(T):
                key = f"{dom}/{amb}/{i}"
                if key in done:
                    continue
                loop3.set_dom(dom)
                rr = random.Random(f"AR16-B-fit/{dom}/{amb}/{i}")
                fit = [(x, Tk["f"](x)) for x in C.inputs(dom, rr, nfit)]
                if any(y is None for _, y in fit):
                    continue
                hy = [Tk["f"](x) for x in hidden]
                good = lambda F: F is not None and all(F(x) == y for x, y in zip(hidden, hy))
                row = {"key": key, "dom": dom, "kind": Tk["kind"], "amb": amb, "i": i, "task": Tk["desc"][:80]}
                # DERIVE
                st = {"queries": 0, "assignments": 0}
                t0 = CPU(); F, info = derive(dom, pairs, fit, Tk["f"], probes, st); cd = CPU() - t0
                obs_all = st["obs"]
                if F is None:
                    t1 = CPU(); n = first_l2(obs_all); cn = CPU() - t1
                    row["DERIVE"] = {"correct": good(l2_fn(n)), "answered": n is not None, "constructed": False, "info": info,
                                     "queries": st["queries"], "cpu": round(cd, 4), "cpu_fallback": round(cn, 3)}
                else:
                    row["DERIVE"] = {"correct": good(F), "answered": True, "constructed": True, "info": info,
                                     "queries": st["queries"], "assignments": st["assignments"], "cpu": round(cd, 4)}
                q = st["queries"]
                # ENUM (AR15 r2 AUTO, fit only)
                cnt = {"v": 0}
                orig = C.Construction.value

                def counted(self, x, A, op, _o=orig):
                    cnt["v"] += 1
                    return _o(self, x, A, op)
                C.Construction.value = counted
                t0 = CPU(); Fe, ie = C.construct(dom, S[dom], fit, probes, deccache, paramcache, CPU() + C.TASK_CPU); ce = CPU() - t0
                C.Construction.value = orig
                t1 = CPU(); n4 = first_l2(fit); c4 = CPU() - t1
                row["ENUM"] = ({"correct": good(Fe), "answered": True, "constructed": True, "info": ie, "cpu": round(ce, 4),
                                "value_evals": cnt["v"]} if Fe else
                               {"correct": good(l2_fn(n4)), "answered": n4 is not None, "constructed": False, "info": ie,
                                "cpu": round(ce, 4), "cpu_fallback": round(c4, 3), "value_evals": cnt["v"]})
                # RANDQ: ENUM with q random extra observations
                rq = random.Random(f"AR16-B-randq/{dom}/{amb}/{i}")
                extra = [(x, Tk["f"](x)) for x in C.inputs(dom, rq, q)]
                fitq = fit + [e for e in extra if e[1] is not None]
                t0 = CPU(); Fr, ir = C.construct(dom, S[dom], fitq, probes, deccache, paramcache, CPU() + C.TASK_CPU); cr = CPU() - t0
                if Fr:
                    row["RANDQ"] = {"correct": good(Fr), "answered": True, "constructed": True, "cpu": round(cr, 4), "extra": len(extra)}
                else:
                    nr = first_l2(fitq)
                    row["RANDQ"] = {"correct": good(l2_fn(nr)), "answered": nr is not None, "constructed": False, "cpu": round(cr, 4),
                                    "extra": len(extra)}
                # NOKQ: search with every DERIVE observation
                t0 = CPU(); nq = first_l2(obs_all); cq = CPU() - t0
                row["NOKQ"] = {"correct": good(l2_fn(nq)), "answered": nq is not None, "constructed": False, "cpu": round(cq, 3)}
                put(p, row)
                print(key, Tk["kind"], {a: int(row[a]["correct"]) for a in ("DERIVE", "ENUM", "RANDQ", "NOKQ")}, "q", q, flush=True)


# ------------------------------------------------------------------ A
CORRUPT = [("list", ("cat", "cat", 0), ("head", "x"), ("last", "x")), ("nat", ("add", "add", 0), ("half", "x"), ("half", "x"))]


def rule_entry(dom, sc, dec, prov, status="OBSERVED"):
    rid = f"rule:{dom}:{sc[0]}:{sc[1]}:{sc[2]}:{repr(dec['h'])}:{repr(dec['t'])}"
    return {"id": rid, "spec": {"form": "RULE", "dom": dom, "schema": list(sc), "dec": [dec["h"], dec["t"]], "base": dec["base"]},
            "unit": {"status": status, "provenance": prov, "evidence_tasks": [], "refuted_on": []}}


def rule_dec(e):
    sp = e["spec"]
    return {"h": _t(sp["dec"][0]), "t": _t(sp["dec"][1]), "base": [tuple(b) if isinstance(b, list) else b for b in sp["base"]]}


def premise_ok(e, inputs, dom):
    """the rule's decomposition g(h x, t x) = x on the task inputs and 50 domain samples (re-verification)"""
    loop3.set_dom(dom)
    sp = e["spec"]; g = loop2.BINARY[sp["schema"][0]]; h, t = _t(sp["dec"][0]), _t(sp["dec"][1])
    xs = list(inputs) + [C.sampler(dom, random.Random("AR16-A-premise/" + dom))() for _ in range(50)]
    for x in xs:
        a, b = C.safe(h, x), C.safe(t, x)
        if a is None or b is None or a == x or b == x:
            continue
        if C.ap(g, a, b) != x:
            return False, x
    return True, None


def gen_tasks(dom, gen):
    r = random.Random(f"AR16-A/gen/{dom}/{gen}")
    T = C.tasks_for(dom, r)
    by = {}
    for t in T:
        by.setdefault(t["kind"], []).append(t)
    want = {"nat": [("NAT-HOM", 5), ("NAT-NON", 3)], "list": [("LIST-HOM", 3), ("LIST-ANTI", 3), ("LIST-NON", 2)]}[dom]
    out = []
    for k, n in want:
        out += by[k][:n]
    return out


ARMS = {"NOMEM": dict(mem=False, src=True, rev=True, corrupt=False), "MEM": dict(mem=True, src=True, rev=True, corrupt=False),
        "MEM-SRC0": dict(mem=True, src="g1", rev=True, corrupt=False), "SRC0-NOMEM": dict(mem=False, src=False, rev=True, corrupt=False),
        "CORRUPT-REV": dict(mem=True, src=True, rev=True, corrupt=True), "CORRUPT-NOREV": dict(mem=True, src=True, rev=False, corrupt=True)}


def run_A():
    S7.predictor = predictor                         # CONS laws are executable wherever a revision ripples
    p, done = ck_rows("A_rows.jsonl")
    for arm, cfg in ARMS.items():
        lib = []                                     # persistent library across generations (memory arms)
        for gen in (1, 2, 3, 4):
            key0 = f"{arm}/{gen}"
            if all(f"{key0}/{d}/{i}" in done for d in ("nat", "list") for i in range(8)):
                lib = done[f"{key0}/list/7"].get("lib_after", lib)
                continue
            # session start: ingest (counterexample revisions, ripple) through the common function
            AR.RIPPLE_RECURSIVE = True
            t0 = CPU()
            lib, ilog = AR.ingest_recursive(lib) if lib else (lib, [])
            ingest_cpu = CPU() - t0
            if not cfg["mem"]:
                lib = []
            if cfg["corrupt"] and gen == 2:
                for dom, sc, h, t in CORRUPT:
                    loop3.set_dom(dom)
                    lib.insert(0, rule_entry(dom, sc, {"h": h, "t": t, "base": []}, "injected (corrupted)"))
            src_ok = cfg["src"] is True or (cfg["src"] == "g1" and gen == 1)
            session = {"S": None, "src_cpu": 0.0, "dec": {}, "dec_cpu": 0.0}
            for dom in ("nat", "list"):
                loop3.set_dom(dom); X.STREAMS = X.LISTS = None
                probes = C.inputs(dom, random.Random("AR16-A-probe/" + dom), 200)
                hidden = C.inputs(dom, random.Random(f"AR16-A-hidden/{dom}/{gen}"), 40)
                for i, Tk in enumerate(gen_tasks(dom, gen)):
                    key = f"{key0}/{dom}/{i}"
                    loop3.set_dom(dom)
                    rr = random.Random(f"AR16-A-fit/{dom}/{gen}/{i}")
                    fit = [(x, Tk["f"](x)) for x in C.inputs(dom, rr, 3)]
                    hy = [Tk["f"](x) for x in hidden]
                    good = lambda F: F is not None and all(F(x) == y for x, y in zip(hidden, hy))
                    row = {"key": key, "arm": arm, "gen": gen, "dom": dom, "i": i, "kind": Tk["kind"], "events": []}
                    st = {"queries": 0, "assignments": 0, "obs": list(fit)}
                    t0 = CPU(); F, info, used = None, None, None
                    c_src = c_dec = c_rule = 0.0
                    # 1. stored rules
                    rules = [e for e in lib if e["spec"].get("form") == "RULE" and e["spec"]["dom"] == dom and e["unit"]["status"] != "REFUTED"]
                    if rules:
                        tr = CPU(); ok_rules = []
                        for e in rules:
                            if cfg["rev"]:
                                ok, cx = premise_ok(e, [x for x, _ in fit], dom)
                                if not ok:
                                    e["unit"]["status"] = "REFUTED"; e["unit"]["refuted_on"].append([key, repr(cx)])
                                    row["events"].append(["rule REFUTED (premise)", e["id"], repr(cx)])
                                    continue
                            ok_rules.append(e)
                        c_rule = CPU() - tr
                        F, info = derive(dom, [(tuple(e["spec"]["schema"]), rule_dec(e)) for e in ok_rules], fit, Tk["f"], probes, st)
                        if F is not None:
                            used = next(e for e in ok_rules if tuple(e["spec"]["schema"]) == tuple(info["schema"])
                                        and [repr(rule_dec(e)["h"]), repr(rule_dec(e)["t"])] == info["dec"])
                    # 2. full pipeline (lazy source acquisition once per session)
                    have_cover = any(e["spec"].get("form") == "COVER" and e["spec"]["dom"] == dom for e in lib)
                    if F is None and src_ok and not have_cover:
                        if session["S"] is None:
                            S, _, sc_ = acquire_source(); session["S"] = S; session["src_cpu"] = sc_; c_src = sc_
                        S = session["S"]
                        td = CPU()
                        for g in {s[0] for s in S[dom]}:
                            if (dom, g) not in session["dec"]:
                                session["dec"][(dom, g)] = C.decompositions(dom, g)
                        c_dec = CPU() - td
                        pairs = [(s, session["dec"][(dom, s[0])]) for s in S[dom]]
                        st2 = {"queries": 0, "assignments": 0}
                        F, info = derive(dom, pairs, fit, Tk["f"], probes, st2)
                        st["queries"] += st2["queries"]; st["obs"] = st2["obs"]
                        if cfg["mem"]:                   # every transferred (schema, decomposition) becomes a rule; coverage recorded
                            for s_, d_ in pairs:
                                if d_ is not None and not any(e["id"] == rule_entry(dom, s_, d_, "")["id"] for e in lib):
                                    lib.append(rule_entry(dom, s_, d_, "source schema (OBSERVED) + target decomposition (OBSERVED)"))
                            lib.append({"id": f"cover:{dom}", "spec": {"form": "COVER", "dom": dom}, "unit": {"status": "OBSERVED"}})
                            if F is not None:
                                used = next(e for e in lib if e["id"] == rule_entry(dom, tuple(info["schema"]),
                                            {"h": eval(info["dec"][0]), "t": eval(info["dec"][1]), "base": []}, "")["id"])
                    cpu = CPU() - t0
                    # 3. fallback: search on every observation (or fit + 5 random observations when nothing was queried)
                    if F is None:
                        obs = st.get("obs") or list(fit)
                        if len(obs) == len(fit):
                            rq = random.Random(f"AR16-A-randq/{dom}/{gen}/{i}")
                            obs = fit + [(x, Tk["f"](x)) for x in C.inputs(dom, rq, 5)]
                        tn = CPU(); n = first_l2(obs); cpu += CPU() - tn
                        row.update(correct=good(l2_fn(n)), answered=n is not None, constructed=False)
                    else:
                        row.update(correct=good(F), answered=True, constructed=True, schema=info["schema"],
                                   rule=used and used["id"], from_corrupt=bool(used and used["unit"]["provenance"].startswith("injected")))
                        # store the constructed law (CONS, depends on the rule) with its evidence
                        rs = used["spec"] if used else None
                        cid = f"cons:{key}"
                        if cfg["mem"] and used is not None:
                            used["unit"]["evidence_tasks"].append(key)
                            lib.append({"id": cid, "spec": {"form": "CONS", "deps": {"lib:lib:" + used["id"]: rs},
                                                            "A": [[k, v] for k, v in info["A"]]},
                                        "unit": {"evidence_points": [[x, y] for x, y in fit]}})
                        # post-check: one fresh observation; a mismatch is a counterexample -> error revision of the law
                        xp = C.inputs(dom, random.Random(f"AR16-A-post/{dom}/{gen}/{i}"), 1)[0]
                        if F(xp) != Tk["f"](xp):
                            row["events"].append(["counterexample", repr(xp)])
                            if used is not None:
                                used["unit"]["refuted_on"].append([key, repr(xp)])
                            if cfg["mem"] and used is not None:
                                lib.append({"id": cid + ".rev", "spec": {"form": "L2", "t": "'x'", "size": 0},
                                            "unit": {"revises": "lib:" + cid, "revision_kind": "error", "evidence_points": []}})
                    row.update(queries=st["queries"], cpu=round(cpu, 4), c_src=round(c_src, 3), c_dec=round(c_dec, 4),
                               c_rule=round(c_rule, 4), ingest_cpu=round(ingest_cpu, 4) if i == 0 and dom == "nat" else 0.0,
                               ingest_log=ilog if i == 0 and dom == "nat" else [], lib_size=len(lib))
                    if dom == "list" and i == 7:
                        row["lib_after"] = lib
                    put(p, row)
                    print(key, Tk["kind"], int(row["correct"]), "k" if row["constructed"] else "-", "q", st["queries"],
                          round(cpu, 3), row["events"][:1], flush=True)


# ------------------------------------------------------------------ P1
_pred = S7.predictor


def predictor(spec):
    """CONS laws execute their rule's construction; every other form is S7's (LC calls back here for its operations)"""
    if isinstance(spec, dict) and spec.get("form") == "CONS":
        (n, rs), = spec["deps"].items()
        dom = rs["dom"]; loop3.set_dom(dom)
        dec = {"h": _t(rs["dec"][0]), "t": _t(rs["dec"][1]), "base": []}
        K = C.Construction(dom, tuple(rs["schema"]), dec)
        A = {_v(k): _v(v) for k, v in spec["A"]}
        G2 = loop2.BINARY[rs["schema"][1]]
        return lambda x: K.value(_v(x), A, G2)
    return _pred(spec)


def _t(t):
    return t if isinstance(t, str) else tuple(_t(a) for a in t)


def _v(v):
    import ast
    if isinstance(v, str):
        try:
            v = ast.literal_eval(v)
        except Exception:
            return v
    return tuple(v) if isinstance(v, list) else v


def run_P1():
    S7.predictor = predictor
    r = random.Random("AR16-P1")
    loop3.set_dom("list")
    U = ["rev", "sort", "tail", "rotl", "dup"]
    res = {"recursive": {"mismatch": 0, "over_invalidated": 0, "kept": 0, "invalidated": 0, "relinked": 0},
           "one_level": {"mismatch": 0, "over_invalidated": 0, "kept": 0, "invalidated": 0}}
    rows = []
    for c in range(32):
        breaking = c % 2 == 1
        rs = {"form": "RULE", "dom": "list", "schema": ["cat", "cat", 0], "dec": [("init", "x"), ("last", "x")], "base": []}
        lib = [{"id": "r", "spec": rs, "unit": {"status": "OBSERVED"}}]
        G = {a: tuple(r.choice(SYM) for _ in range(r.randrange(1, 3))) for a in SYM}
        cons = []
        for k in range(r.randrange(2, 4)):
            # some laws are palindrome-safe: evidence on single-symbol inputs survives a pi flip
            xs = [(r.choice(SYM),) * r.randrange(1, 4)] if r.random() < 0.3 else C.inputs("list", r, 2)
            A = [[repr((a,)), G[a]] for a in SYM]
            sp = {"form": "CONS", "deps": {"lib:lib:r": rs}, "A": A}
            pr = predictor(sp)
            ev = [[x, pr(x)] for x in xs]
            lib.append({"id": f"c{k}", "spec": sp, "unit": {"evidence_points": ev}}); cons.append(f"c{k}")
        for k in range(r.randrange(1, 4)):                     # LC laws over a construction (C10 form), possibly nested
            base = r.choice(cons + [e["id"] for e in lib if e["id"].startswith("l")])
            bsp = next(e["spec"] for e in lib if e["id"] == base)
            n = "lib:lib:" + base
            sp = {"form": "LC", "t": repr((r.choice(U), (n, "x"))), "size": 2, "ops": {n: bsp}}
            pr = S7.predictor(sp)
            xs = C.inputs("list", r, 2)
            lib.append({"id": f"l{k}", "spec": sp, "unit": {"evidence_points": [[x, pr(x)] for x in xs]}})
        new = dict(rs, schema=["cat", "cat", 1]) if breaking else dict(rs, dec=[("head", "x"), ("tail", "x")])
        lib.append({"id": "r.rev", "spec": new, "unit": {"revises": "lib:r", "revision_kind": "error", "status": "OBSERVED"}})
        # ground truth: each entry rebuilt with the new rule, kept iff it (and everything below it) reproduces its evidence
        def truth(e, memo={}):
            sp = AR.rebuild(e["spec"], {"r": ("r.rev", new)})
            ok = True
            for d in AR.refs(e["spec"]) - {"r"}:
                de = next(x for x in lib if x["id"] == d)
                ok &= truth(de)
            EG = AR.evidence(e.get("unit"))
            p_ = S7.predictor(sp)
            return ok and bool(EG) and all(AR._safe(p_, x) == y for x, y in EG)
        laws = [e for e in lib if e["spec"].get("form") in ("CONS", "LC")]
        T = {e["id"]: truth(e) for e in laws}
        for mode in ("recursive", "one_level"):
            AR.RIPPLE_RECURSIVE = mode == "recursive"
            out, log = AR.ingest(lib)
            AR.RIPPLE_RECURSIVE = False
            kept = {e["id"]: e for e in out}
            for e in laws:
                k = kept.get(e["id"])
                if k is None:
                    res[mode]["invalidated"] += 1
                    res[mode]["over_invalidated"] += T[e["id"]]
                    continue
                res[mode]["kept"] += 1
                bad = "r" in AR.refs(k["spec"]) or not T[e["id"]]
                if not bad:
                    p_ = S7.predictor(k["spec"])
                    bad = not all(AR._safe(p_, x) == y for x, y in AR.evidence(k.get("unit")))
                res[mode]["mismatch"] += bad
            if mode == "recursive":
                res[mode]["relinked"] += sum(1 for l in log if l[0] == "relinked")
        rows.append({"chain": c, "breaking": breaking, "entries": len(laws), "truth_kept": sum(T.values())})
    S7.predictor = _pred
    out = {"result": res, "chains": rows}
    json.dump(out, open(os.path.join(OUT, "P1.json"), "w"), indent=1, default=str)
    print(json.dumps(res, indent=1))


# ------------------------------------------------------------------ R
def run_R():
    p, done = ck_rows("R_rows.jsonl")
    t0 = CPU(); S, ops, src_cpu = acquire_source(); src_cpu = CPU() - t0
    for dom in ("nat", "list"):
        loop3.set_dom(dom); X.STREAMS = X.LISTS = None
        tonly = [(g, g2, pi) for g in ops[dom][1] for g2 in ops[dom][1] for pi in (0, 1)]
        dec_a, dec_t, par_a, par_t = {}, {}, {}, {}
        probes = C.inputs(dom, random.Random("AR16-R-probe/" + dom), 200)
        hidden = C.inputs(dom, random.Random("AR16-R-hidden/" + dom), 40)
        T = C.tasks_for(dom, random.Random("AR16-R/" + dom))
        put(p, {"key": f"meta/{dom}", "src_cpu": src_cpu, "auto_schemas": [list(s) for s in S[dom]], "tonly_n": len(tonly)})
        for amb, nfit in (("low", 16), ("high", 3)):
            for i, Tk in enumerate(T):
                key = f"{dom}/{amb}/{i}"
                if key in done:
                    continue
                loop3.set_dom(dom)
                rr = random.Random(f"AR16-R-fit/{dom}/{amb}/{i}")
                fit = [(x, Tk["f"](x)) for x in C.inputs(dom, rr, nfit)]
                if any(y is None for _, y in fit):
                    continue
                hy = [Tk["f"](x) for x in hidden]
                good = lambda F: F is not None and all(F(x) == y for x, y in zip(hidden, hy))
                row = {"key": key, "dom": dom, "kind": Tk["kind"], "amb": amb, "i": i}
                t1 = CPU(); n4 = first_l2(fit); c4 = CPU() - t1
                nok = {"correct": good(l2_fn(n4)), "answered": n4 is not None, "cpu": round(c4, 3)}
                row["NOK"] = nok
                for arm, sch, dc, pc in (("AUTO", S[dom], dec_a, par_a), ("TONLY", tonly, dec_t, par_t)):
                    t1 = CPU(); F, info = C.construct(dom, sch, fit, probes, dc, pc, CPU() + C.TASK_CPU); c = CPU() - t1
                    row[arm] = ({"correct": good(F), "answered": True, "constructed": True, "cpu": round(c, 4), "why": info["why"]} if F else
                                {"correct": nok["correct"], "answered": nok["answered"], "constructed": False,
                                 "cpu": round(c + c4, 4), "why": info["why"]})
                put(p, row)
                print(key, Tk["kind"], {a: int(row[a]["correct"]) for a in ("NOK", "AUTO", "TONLY")}, flush=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    {"B": run_B, "A": run_A, "P1": run_P1, "R": run_R}[sys.argv[1]]()
