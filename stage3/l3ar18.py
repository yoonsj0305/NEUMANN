"""AR18 (contract results/L3/L3_AR18_CONTRACT.md).
P0  unified knowledge: every entry with a function meaning (L2, CONS, LC) is derivation material; semantic duplicates
    merged by behaviour signature; rule duplicates not stored; recursive development (materials from constructions)
P1  nat / rel with the same code; acquired laws join the unary operations of the decomposition search
P2  structural information selection (STRUCT2) vs STRUCT / QBC / RANDOM
Usage: python3 l3ar18.py P0 | P1 | P2"""
import json, os, random, sys, time
import loop2, loop3
import l3s7_axiom as S7, l3ar_axiom as AR
import l3ar15_construct as C
import l3ar16 as A16
import l3ar17 as A17

C.R2 = True
OUT = "results/L3/ar18"
CPU = time.process_time
SYM = C.SYM
A17.rule_dec = lambda sp: {"h": A16._t(sp["dec"][0]), "t": A16._t(sp["dec"][1]),
                           "base": [tuple(b) if isinstance(b, list) else b for b in sp.get("base", [])]}
FN_FORMS = ("L2", "CONS", "LC")
SEEDP = "AR18"        # seed prefix of fit/hidden inputs (AR19 sets another for independent tasks)


def sampler(dom, r):
    return C.sampler(dom, r) if dom != "list" else (lambda: tuple(r.choice(SYM) for _ in range(r.randrange(1, 10))))


def canon(dom):
    r = random.Random("AR18-sig/" + dom)
    s = sampler(dom, r)
    return [s() for _ in range(40)]


def signature(dom, sp):
    loop3.set_dom(dom)
    f = S7.predictor(sp)
    return tuple(repr(AR._safe(f, x)) for x in canon(dom))


def uses_cons(sp):
    """True if the entry's dependency closure contains a construction (CONS) used as material"""
    for v in (sp.get("deps") or {}).values():
        if v.get("form") == "CONS" or uses_cons(v):
            return True
    return False


def materials(dom, lib, mode):
    fns = [e for e in lib if e["spec"].get("form") in FN_FORMS and e["spec"].get("form") != "RULE"]
    if mode == "LEGACY":
        return [e for e in fns if e["spec"]["form"] == "L2"], 0
    if mode == "L2ONLY":
        return [e for e in fns if e["spec"]["form"] == "L2"], 0
    if mode == "NODEDUP":
        return fns, 0
    seen, out, dup = {}, [], 0
    for e in fns:
        s = e.setdefault("_sig", signature(dom, e["spec"]))
        if s in seen:
            dup += 1; continue
        seen[s] = e["id"]; out.append(e)
    return out, dup


def rule_evidence(dom, sp, seed):
    """a rule's own evidence: its combiner's behaviour on 20 sampled pairs (verified by the same ingest)"""
    c = A17.comb_fn(sp)
    r = random.Random("AR18-rev/" + seed)
    s = sampler(dom, r)
    out = []
    for _ in range(20):
        u, v = s(), s()
        out.append([(u, v), C.ap(c, u, v)])
    return out


class with_laws:
    """acquired laws as unary operations of the domain (they survive set_dom while active)"""
    def __init__(self, ops):
        self.ops = ops

    def __enter__(self):
        self.orig = loop3.set_dom
        ops = self.ops

        def set_dom(d):
            self.orig(d)
            loop2.UNARY.update(ops)
        loop3.set_dom = set_dom
        C.loop3.set_dom = set_dom
        return self

    def __exit__(self, *a):
        loop3.set_dom = self.orig
        C.loop3.set_dom = self.orig


def rule_sig(dom, sp):
    c = A17.comb_fn(sp)
    r = random.Random("AR18-rsig/" + dom)
    s = sampler(dom, r)
    pairs = [(s(), s()) for _ in range(40)]
    return (sp["g"], sp["pi"], repr(sp["dec"]), tuple(repr(C.ap(c, u, v)) for u, v in pairs))


# ------------------------------------------------------------------ DERIVE (domain-general)
def derive2(dom, rules, fit, ask, probes, st):
    loop3.set_dom(dom)
    obs = dict(fit)
    cands = []
    for e, sp in rules:
        dec = A17.rule_dec(sp)
        K = C.Construction(dom, (sp["g"], sp["g"], sp["pi"]), dec)
        base = set(dec["base"]); ok = True
        for x in [x for x, _ in fit] + list(probes):
            bs = K.base_of(x)
            if bs is None:
                ok = False; break
            base |= bs
        if ok and len(base) <= 16:
            cands.append((e, sp, K, sorted(base, key=repr), A17.comb_fn(sp)))
    for b in sorted({b for c in cands for b in c[3]}, key=repr):
        if b not in obs:
            obs[b] = ask(b); st["queries"] += 1
    alive = []
    for e, sp, K, base, c in cands:
        A = {b: obs[b] for b in base}
        if any(v is None for v in A.values()):
            continue
        if any(C.ap(c, *((A[b1], A[b2]) if sp["pi"] == 0 else (A[b2], A[b1]))) != A[b3]
               for b1, b2, b3 in C.closure_constraints(K, base)):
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
    st["obs"] = list(obs.items())
    if not alive:
        return None, None, None
    f, e, sp, A = alive[0]
    if not A16.complete_on(f, probes):
        return None, None, None
    return f, (e, sp), A


# ------------------------------------------------------------------ one generational system (any domain)
def run_system(dom, gens, arm, mode, derive, ablate_g3, rows_path, put, base_rules_fn, probes, extra_ops=False):
    lib, pcache, rsigs = [], {}, set()
    for gen, tasks in gens:
        mmode = mode
        if gen == 3 and ablate_g3:
            lib = [e for e in lib if not (e["spec"].get("form") == "RULE" and uses_cons(e["spec"]))]
            rsigs = {rule_sig(dom, e["spec"]) for e in lib if e["spec"].get("form") == "RULE"}
            mmode = "L2ONLY"
        hidden_r = random.Random(f"{SEEDP}-hidden/{dom}/{gen}")
        hidden = [sampler(dom, hidden_r)() for _ in range(40)] if dom != "nat" else [hidden_r.randrange(0, 301) for _ in range(40)]
        for i, Tk in enumerate(tasks):
            key = f"{dom}/{arm}/{gen}/{i}"
            loop3.set_dom(dom)
            rr = random.Random(f"{SEEDP}-fit/{dom}/{gen}/{i}")
            fit = [(x, Tk["f"](x)) for x in C.inputs(dom, rr, Tk["nfit"])] if dom != "rel" else \
                  [(x, Tk["f"](x)) for x in (sampler(dom, rr)() for _ in range(Tk["nfit"]))]
            hy = [Tk["f"](x) for x in hidden]
            good = lambda F: F is not None and all(F(x) == y for x, y in zip(hidden, hy))
            st = {"queries": 0, "obs": list(fit)}
            row = {"key": key, "dom": dom, "arm": arm, "gen": gen, "i": i, "kind": Tk["kind"], "desc": Tk["desc"][:90]}
            t0 = CPU(); F = used = A = None; how = None; ncand = 0; ndup = 0
            rules = [(e, e["spec"]) for e in lib if e["spec"].get("form") == "RULE"]
            if rules:
                F, used, A = derive2(dom, rules, fit, Tk["f"], probes, st)
                how = "stored rule" if F else None
            if F is None and not any(e["spec"].get("form") == "RULE" and A17.depth(e["spec"]) == 0 for e in lib) and Tk["kind"] != "LAW":
                for sp in base_rules_fn():
                    rid = f"rule_{sp['g']}_{sp['op']}_{sp['pi']}"
                    lib.append({"id": rid, "spec": sp, "unit": {"status": "OBSERVED"}}); rsigs.add(rule_sig(dom, sp))
                rules = [(e, e["spec"]) for e in lib if e["spec"].get("form") == "RULE"]
                if rules:
                    F, used, A = derive2(dom, rules, fit, Tk["f"], probes, st)
                    how = "base rule (source)" if F else None
            if F is None and derive:
                mats, ndup = materials(dom, lib, mmode)
                cand = []
                for re_ in [e for e in lib if e["spec"].get("form") == "RULE"]:
                    for le in mats:
                        ok = premise(dom, re_["spec"], le["spec"], pcache)
                        if not ok:
                            continue
                        sp = A17.derived_spec(re_, le)
                        sp["dom"] = dom
                        rid = f"{re_['id']}|{le['id']}"
                        if any(e["id"] == rid for e in lib):
                            continue
                        if mode != "NODEDUP" and rule_sig(dom, sp) in rsigs:
                            continue                     # an equivalent rule is already stored
                        cand.append(({"id": rid}, sp))
                ncand = len(cand)
                if cand:
                    F, used, A = derive2(dom, cand, fit, Tk["f"], probes, st)
                    if F is not None:
                        how = "derived now"
                        e, sp = used
                        ent = {"id": e["id"], "spec": sp, "unit": {"status": "OBSERVED", "uses": 0,
                                                                   "evidence_points": rule_evidence(dom, sp, e["id"])}}
                        lib.append(ent); rsigs.add(rule_sig(dom, sp)); used = (ent, sp)
            cpu = CPU() - t0
            if F is not None:
                e, sp = used
                e["unit"]["uses"] = e["unit"].get("uses", 0) + 1
                row.update(correct=good(F), answered=True, constructed=True, how=how, rule=e["id"], rule_depth=A17.depth(sp),
                           rule_uses_cons=uses_cons(sp))
                lib.append({"id": f"cons_{key.replace(':', '_')}", "spec": {"form": "CONS", "deps": {"lib:lib:" + e["id"]: sp},
                                                                            "A": [[repr(k), v] for k, v in A.items()]},
                            "unit": {"evidence_points": [[x, y] for x, y in fit]}})
            else:
                tn = CPU(); n = A16.first_l2(st["obs"]); cpu += CPU() - tn
                row.update(correct=good(A16.l2_fn(n)), answered=n is not None, constructed=False, how="L2")
                if n is not None:
                    lib.append({"id": f"law_{key.replace(':', '_')}", "spec": {"form": "L2", "t": repr(n), "size": C.tsize(n)},
                                "unit": {"evidence_points": [[x, y] for x, y in st["obs"]]}})
            row.update(queries=st["queries"], cpu=round(cpu, 4), n_candidates=ncand, material_dups=ndup,
                       lib_rules=sum(1 for e in lib if e["spec"].get("form") == "RULE"))
            put(rows_path, row)
            print(key, Tk["kind"], Tk["desc"][:30], int(row["correct"]), row["how"], row.get("rule_depth"),
                  "cons" if row.get("rule_uses_cons") else "", "cand", ncand, flush=True)
    return lib


def premise(dom, rule_sp, law_sp, cache):
    key = (repr(rule_sig(dom, rule_sp)), repr(signature(dom, law_sp)))
    if key in cache:
        return cache[key]
    c, L, post = A17.comb_fn(rule_sp), S7.predictor(law_sp), A17.range_post(rule_sp)
    r = random.Random("AR18-premise/" + dom)
    s = sampler(dom, r)
    n, ok = 0, True
    for _ in range(900):
        u, v = post(s()), post(s())
        if u is None or v is None:
            continue
        a = C.ap(c, u, v); Lu, Lv = L(u), L(v)
        if a is None or Lu is None or Lv is None:
            continue
        b = C.ap(c, Lu, Lv)
        if b is None:
            continue
        n += 1
        if L(a) != L(b):
            ok = False; break
        if n >= 300:
            break
    cache[key] = ok and n >= 100
    return cache[key]


# ------------------------------------------------------------------ P0 (list)
def list_tasks(gen):
    loop3.set_dom("list")
    r = random.Random(f"AR18-P0/{gen}")
    T = []
    hom = lambda anti: A17.hom_task(r, anti)
    if gen == 1:
        for anti in (False, False, True, True):
            f, d = hom(anti); T.append({"kind": d[0], "f": f, "desc": repr(d[1]), "nfit": 3})
        for t in [("sort", "x"), ("dedup", "x"), ("head", "x"), ("last", "x"), ("rev", "x"), ("evens", "x"), ("rotl", "x")]:
            T.append({"kind": "LAW", "f": (lambda t: (lambda x: C.safe(t, x)))(t), "desc": repr(t), "nfit": 16})
        return T
    posts = ([("sort",)] * 2 + [("dedup",)] * 2 + [("head", "sort")] * 2 + [("last", "sort")] * 2 if gen == 2 else
             [("last", "sort")] * 2 + [("head", "dedup")] * 2 + [("dedup", "sort")] * 2 + [("last",)] * 2)
    for post in posts:
        f0, d = hom(r.random() < 0.5)
        T.append({"kind": "COMP", "f": (lambda f0, post: (lambda x: A17._post(post, f0(x))))(f0, post),
                  "desc": f"{'.'.join(post)} . {d[0]} {d[1]}", "nfit": 3, "post": post})
    for anti in (False, True):
        f, d = hom(anti); T.append({"kind": d[0], "f": f, "desc": repr(d[1]), "nfit": 3})
    others = [t for t in C.tasks_for("list", random.Random(f"AR18-P0-non/{gen}")) if t["kind"] == "LIST-NON"][:2]
    for t in others:
        T.append({"kind": "NON", "f": t["f"], "desc": t["desc"], "nfit": 3})
    return T


def list_base_rules():
    S, _, _ = A16.acquire_source()
    out = []
    for sc in S["list"]:
        dec = C.decompositions("list", sc[0])
        if dec is None:
            continue
        out.append({"form": "RULE", "dom": "list", "g": sc[0], "op": sc[1], "pi": sc[2], "dec": [dec["h"], dec["t"]],
                    "base": [list(b) for b in dec["base"]]})
    return out


def run_P0():
    S7.predictor = A17.predictor
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "P0_rows.jsonl")
    if os.path.exists(p):
        os.rename(p, p.replace(".jsonl", f"_interrupted{int(time.time())}.jsonl"))
    probes = C.inputs("list", random.Random("AR18-P0-probe"), 200)
    gens = [(g, list_tasks(g)) for g in (1, 2, 3)]
    libs = {}
    for arm, mode, abl in (("UNI", "UNI", False), ("LEGACY", "LEGACY", False), ("UNI-NODEDUP", "NODEDUP", False), ("UNI-ABLATE", "UNI", True)):
        libs[arm] = run_system("list", gens, arm, mode, True, abl, p, A16.put, list_base_rules, probes)
    integrity(libs["UNI"])


def integrity(lib):
    """revise the material 'last' (whatever its form) through the same ingest; equivalent vs breaking"""
    dom = "list"
    last_sig = signature(dom, {"form": "L2", "t": repr(("last", "x")), "size": 1})
    mat = next((e for e in lib if e["spec"].get("form") in FN_FORMS and signature(dom, e["spec"]) == last_sig
                and any(e["id"] in AR.refs(x["spec"]) for x in lib)), None)
    res = {"material": mat and mat["id"], "material_form": mat and mat["spec"]["form"]}
    if mat is None:
        json.dump(res, open(os.path.join(OUT, "integrity.json"), "w"), indent=1); print(res); return
    ev = [[x, AR._safe(S7.predictor(mat["spec"]), x)] for x in canon(dom)[:12]]
    for kind, new_t in (("equivalent", ("last", "x")), ("breaking", ("head", "x"))):
        rev = {"id": mat["id"] + ".rev", "spec": {"form": "L2", "t": repr(new_t), "size": 1},
               "unit": {"revises": "lib:" + mat["id"], "revision_kind": "error", "evidence_points": ev}}
        AR.RIPPLE_RECURSIVE = True
        out, log = AR.ingest(lib + [rev])
        AR.RIPPLE_RECURSIVE = False
        kept = {e["id"]: e for e in out}
        dep = [e for e in lib if mat["id"] in AR.refs(e["spec"])]
        mismatch = over = 0
        for e in dep:
            new_sp = AR.rebuild(e["spec"], {mat["id"]: (rev["id"], rev["spec"])})
            pr = S7.predictor(new_sp)
            EG = AR.evidence(e.get("unit"))
            truth = bool(EG) and all(AR._safe(pr, x) == y for x, y in EG)
            k = kept.get(e["id"])
            if k is None:
                over += truth
            else:
                mismatch += (mat["id"] in AR.refs(k["spec"])) or not truth
        others = [e for e in lib if e["id"] != mat["id"] and mat["id"] not in AR.refs(e["spec"])]
        res[kind] = {"dependents": len(dep), "kept": sum(1 for e in dep if e["id"] in kept), "mismatch": mismatch,
                     "over_invalidated": over, "unrelated_lost": sum(1 for e in others if e["id"] not in kept),
                     "log": {a: sum(1 for l in log if l[0] == a) for a in ("superseded", "relinked", "invalidated")}}
    json.dump(res, open(os.path.join(OUT, "integrity.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


# ------------------------------------------------------------------ P1 (nat, rel)
NAT_LAWS = [("sub", "x", ("dbl", ("half", "x"))), ("half", "x"), ("sq", "x"), ("dec", "x"), ("sub", "x", ("half", "x"))]
REL_LAWS = [("conv", "x"), ("comp", "x"), ("ident", "x"), ("inter", "x", ("ident", "x")), ("inter", "x", ("comp", ("ident", "x"))),
            ("union", "x", ("conv", "x"))]


def run_P1():
    S7.predictor = A17.predictor
    os.makedirs(OUT, exist_ok=True)
    res = {}
    # rel: laws first (L2 on 16 points), then the decomposition search with the laws as unary operations
    loop3.set_dom("rel")
    r = random.Random("AR18-P1-rel")
    laws = []
    for t in REL_LAWS:
        xs = [sampler("rel", r)() for _ in range(16)]
        n = A16.first_l2([(x, C.safe(t, x)) for x in xs])
        laws.append(n)
    ops = {f"law{k}": (lambda n: (lambda x: C.safe(n, x)))(n) for k, n in enumerate(laws) if n is not None}
    t0 = CPU()
    with with_laws(ops):
        decs = {g: C.decompositions("rel", g, seed="AR18-decomp") for g in list(loop2.BINARY)}
        n_ops = len(loop2.UNARY)
    res["rel"] = {"laws": [repr(n) for n in laws], "unary_ops_in_search": n_ops,
                  "decompositions_with_laws": {g: (d and [repr(d["h"]), repr(d["t"]), len(d["base"])]) for g, d in decs.items()},
                  "cpu": round(CPU() - t0, 2)}
    loop3.set_dom("rel")
    res["rel"]["verdict"] = "applicable" if any(decs.values()) else "not applicable (no finite-base decomposition, laws included)"
    print("rel", res["rel"], flush=True)
    # nat: generational system, laws as operations in the decomposition search as well
    p = os.path.join(OUT, "P1_rows.jsonl")
    if os.path.exists(p):
        os.rename(p, p.replace(".jsonl", f"_interrupted{int(time.time())}.jsonl"))
    loop3.set_dom("nat")
    rn = random.Random("AR18-P1-nat")
    g1 = [{"kind": "HOM", "f": (lambda c: (lambda x: c * x))(c), "desc": f"{c}*x", "nfit": 3} for c in (rn.randrange(2, 61) for _ in range(3))]
    g1 += [{"kind": "LAW", "f": (lambda t: (lambda x: C.safe(t, x)))(t), "desc": repr(t), "nfit": 16} for t in NAT_LAWS]
    par = NAT_LAWS[0]
    g2 = [{"kind": "COMP", "f": (lambda c: (lambda x: C.safe(par, c * x)))(c), "desc": f"parity . {c}*x", "nfit": 3}
          for c in (rn.randrange(2, 61) for _ in range(4))]
    g2 += [{"kind": "HOM", "f": (lambda c: (lambda x: c * x))(c), "desc": f"{c}*x", "nfit": 3} for c in (rn.randrange(2, 61) for _ in range(2))]
    non = [t for t in C.tasks_for("nat", random.Random("AR18-P1-nat-non")) if t["kind"] == "NAT-NON"][:2]
    g2 += [{"kind": "NON", "f": t["f"], "desc": t["desc"], "nfit": 3} for t in non]

    def nat_rules():
        S, _, _ = A16.acquire_source()
        out = []
        for sc in S["nat"]:
            d = C.decompositions("nat", sc[0])
            if d is not None:
                out.append({"form": "RULE", "dom": "nat", "g": sc[0], "op": sc[1], "pi": sc[2], "dec": [d["h"], d["t"]], "base": list(d["base"])})
        return out
    probes = C.inputs("nat", random.Random("AR18-P1-nat-probe"), 200)
    for arm, der in (("UNI", True), ("NODERIV", False)):
        run_system("nat", [(1, g1), (2, g2)], arm, "UNI", der, False, p, A16.put, nat_rules, probes)
    # nat: the same decomposition search with the acquired nat laws as operations (recorded)
    loop3.set_dom("nat")
    rl = random.Random("AR18-P1-nat-laws")
    nlaws = [A16.first_l2([(x, C.safe(t, x)) for x in (rl.randrange(0, 300) for _ in range(16))]) for t in NAT_LAWS]
    nops = {f"law{k}": (lambda n: (lambda x: C.safe(n, x)))(n) for k, n in enumerate(nlaws) if n is not None}
    with with_laws(nops):
        nd = {g: C.decompositions("nat", g, seed="AR18-decomp") for g in list(loop2.BINARY)}
    res["nat"] = {"laws": [repr(n) for n in nlaws], "decompositions_with_laws": {g: (d and [repr(d["h"]), repr(d["t"]), len(d["base"])])
                                                                                 for g, d in nd.items()}}
    loop3.set_dom("nat")
    json.dump(res, open(os.path.join(OUT, "P1_decomp.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


# ------------------------------------------------------------------ P2
def select_struct2(obs, rules, dec, Q, probes):
    cat = loop2.BINARY["cat"]
    cs = A17.candidates(obs, rules, dec, probes)
    if not cs:
        return None
    seen = {x for x, _ in obs}
    undet = {b for sp, K, A, base in cs for b in base if b not in A}
    K0 = cs[0][1]
    best, bx = 0, None
    for x in Q:
        if x in seen:
            continue
        u = (K0.base_of(x) or set()) & undet
        rb = 1 if len(u) == 1 else 0
        preds = set()
        for sp, K, A, base in cs:
            B = dict(A)
            for b in base:
                if b not in B:
                    B[b] = (("?", b),)
            preds.add(K.value(x, B, cat))
        sc = rb + (1 if len(preds) > 1 else 0)
        if sc > best or (sc == best and bx is not None and sc > 0 and len(x) < len(bx)):
            best, bx = sc, x
    if bx is None:
        for sp, K, A, base in cs:
            for b in base:
                if b not in A and b not in seen:
                    return b
    return bx


def run_P2():
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "P2_rows.jsonl")
    if os.path.exists(p):
        os.rename(p, p.replace(".jsonl", f"_interrupted{int(time.time())}.jsonl"))
    loop3.set_dom("list")
    dec = C.decompositions("list", "cat")
    rules = [({"pi": pi}, C.Construction("list", ("cat", "cat", pi), dec), None) for pi in (0, 1)]
    r0 = random.Random("AR18-P2-pool")
    pool = [A17.skew_list(r0) for _ in range(200)]
    Q = list(dict.fromkeys(pool + [(a,) for a in SYM] + [(a, b) for a in SYM for b in SYM]))
    probes = [A17.skew_list(random.Random("AR18-P2-probe/%d" % i)) for i in range(200)]
    hidden = [A17.skew_list(random.Random("AR18-P2-hidden/%d" % i)) for i in range(200)]
    rt = random.Random("AR18-P2-tasks")
    T = []
    for anti in (False, True):
        for _ in range(32):
            f, d = A17.hom_task(rt, anti); T.append((d[0], f))
    BUD = (0, 1, 2, 3, 4, 6)
    for ti, (kind, f) in enumerate(T):
        for pol in ("STRUCT2", "STRUCT", "QBC", "RANDOM"):
            ri = random.Random(f"AR18-P2-init/{ti}")
            obs = [(x, f(x)) for x in ri.sample(pool, 3)]
            rq = random.Random(f"AR18-P2-rand/{ti}"); rc = random.Random(f"AR18-P2-qbc/{ti}")
            row = {"key": f"{ti}/{pol}", "task": ti, "kind": kind, "policy": pol, "by_budget": {}}
            sel = 0.0
            for k in range(0, max(BUD) + 1):
                if k in BUD:
                    row["by_budget"][k] = A17.judge(obs, rules, dec, probes, hidden, f)
                if k == max(BUD):
                    break
                t0 = CPU()
                x = select_struct2(obs, rules, dec, Q, probes) if pol == "STRUCT2" else A17.select(pol, obs, rules, dec, Q, probes, rq, rc)
                sel += CPU() - t0
                if x is None:
                    x = rq.choice(Q)
                obs.append((x, f(x)))
            row["select_cpu"] = round(sel, 4)
            A16.put(p, row)
        print(ti, kind, flush=True)


if __name__ == "__main__":
    {"P0": run_P0, "P1": run_P1, "P2": run_P2}[sys.argv[1]]()
