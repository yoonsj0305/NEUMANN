"""Phase B differential / regression verification system (contract results/L3/PHASEB_CONTRACT.md).
Independent of the engines: it never imports engine code for its judgments. Engines are compared through their
recorded outputs (rows, value tables, knowledge tables). The reference enumerator and the reference nat semantics
below are separate implementations written from the declared semantics.

Checks (each returns a list of differences; empty = no difference):
  C1 semantic equivalence   value tables of two evaluators on the same (term, input) grid
  C2 capability / wrongs    per-task verdict tables: lost solves, new wrongs (gains reported separately)
  C3 scope preservation     knowledge tables {kid: {n: value|None}}: shrink, growth, value change
  C4 pruning soundness      engine-found term size vs the reference minimal size for the same leaves and target
  C5 budget interference    tasks solved without an extra candidate source but lost with it (cap reached or not)
  C6 compute                net total (process CPU or work units) — a decrease in one path offset by another is not a saving
Usage: python3 l3pb_diff.py selftest | hb3 | hb1 | hb4 | hb5"""
import itertools, json, os, random, subprocess, sys, collections, ast

HERE = os.path.dirname(os.path.abspath(__file__))
PB = os.path.join(HERE, "results/L3/phaseB")
BIG = 10 ** 15
# ---------------------------------------------------------------- reference nat semantics (declared; per-node bound)
RU = {"inc": lambda a: a + 1, "dec": lambda a: max(0, a - 1), "dbl": lambda a: 2 * a, "half": lambda a: a // 2, "sq": lambda a: a * a}
RB = {"add": lambda a, b: a + b, "sub": lambda a, b: max(0, a - b), "mul": lambda a, b: a * b,
      "div": lambda a, b: a // b if b else None, "mod": lambda a, b: a % b if b else None, "max": max, "min": min}


def ref_ev(t, env, U=RU, B=RB):
    if isinstance(t, str):
        return env.get(t)
    a = ref_ev(t[1], env, U, B)
    if a is None:
        return None
    if len(t) == 2:
        v = U[t[0]](a)
    else:
        b = ref_ev(t[2], env, U, B)
        if b is None:
            return None
        v = B[t[0]](a, b)
    return None if v is None or v > BIG else v


def ref_min_size(leaves, ys, max_ops, U=RU, B=RB):
    """independent bottom-up enumeration with exact value-vector deduplication; minimal operation count or None"""
    seen = {}
    lv = {0: []}
    for n, v in leaves.items():
        if v not in seen:
            seen[v] = 0; lv[0].append(v)
    if ys in seen:
        return 0
    for s in range(1, max_ops + 1):
        cur = set()
        for v in lv[s - 1]:
            for f in U.values():
                w = tuple(None if a is None else f(a) for a in v)
                if any(b is None or b > BIG for b in w) or w in seen or w in cur:
                    continue
                if w == ys:
                    return s
                cur.add(w)
        for a in range(s):
            for v1 in lv[a]:
                for v2 in lv[s - 1 - a]:
                    for f in B.values():
                        w = tuple(f(p, q) for p, q in zip(v1, v2))
                        if any(b is None or b > BIG for b in w) or w in seen or w in cur:
                            continue
                        if w == ys:
                            return s
                        cur.add(w)
        for w in cur:
            seen[w] = s
        lv[s] = list(cur)
    return None


def nops(t):
    return 0 if isinstance(t, str) else 1 + sum(nops(c) for c in t[1:])


# ---------------------------------------------------------------- checks
def c1_semantics(tab_a, tab_b, terms, inputs):
    out = []
    for i, (ra, rb) in enumerate(zip(tab_a, tab_b)):
        for j, (a, b) in enumerate(zip(ra, rb)):
            if a != b:
                out.append({"term": terms[i], "x": inputs[j], "a": a, "b": b})
    return out


def c2_capability(ref_rows, cand_rows):
    R = {r["id"]: r["verdict"] for r in ref_rows}
    C = {r["id"]: r["verdict"] for r in cand_rows}
    lost = [k for k in R if R[k] == "VERIFIED" and C.get(k) != "VERIFIED"]
    new_wrong = [k for k in C if C[k] == "WRONG" and R.get(k) != "WRONG"]
    gained = [k for k in C if C[k] == "VERIFIED" and R.get(k) != "VERIFIED"]
    missing = [k for k in R if k not in C]
    return {"lost": lost, "new_wrong": new_wrong, "missing": missing, "gained": gained}


def c3_scope(ref_k, cand_k):
    out = []
    for kid, ra in ref_k.items():
        ca = cand_k.get(kid)
        if ca is None:
            out.append({"kid": kid, "kind": "missing"}); continue
        for n, v in ra.items():
            w = ca.get(n)
            if v is not None and w is None:
                out.append({"kid": kid, "n": n, "kind": "shrink"})
            elif v is None and w is not None:
                out.append({"kid": kid, "n": n, "kind": "growth"})
            elif v != w:
                out.append({"kid": kid, "n": n, "kind": "value", "ref": v, "cand": w})
    return out


def c4_pruning(cases, max_ops=4):
    """cases: [{id, leaves, ys, found}] with found = engine term (tuple) or None.
    Difference if the engine term is larger than the reference minimum, or the engine found none while the reference
    finds one within the engine's explored size (given as 'explored', default max_ops)."""
    out, checked = [], 0
    for c in cases:
        m = ref_min_size(c["leaves"], c["ys"], max_ops)
        if m is None:
            continue
        checked += 1
        f = c.get("found")
        if f is None:
            if m <= c.get("explored", max_ops):
                out.append({"id": c["id"], "kind": "missed", "ref_min": m})
        elif nops(f) > m:
            out.append({"id": c["id"], "kind": "not_minimal", "ref_min": m, "engine": nops(f)})
    return out, checked


def c5_budget(rows_without, rows_with, cap):
    A = {r["id"]: r for r in rows_without}
    out = []
    for r in rows_with:
        a = A.get(r["id"])
        if a and a["verdict"] == "VERIFIED" and r["verdict"] != "VERIFIED":
            out.append({"id": r["id"], "with": r["verdict"], "cpu_with": r["cpu"], "cap_reached": r["cpu"] >= cap * 0.98, "cpu_without": a["cpu"]})
    return out


def c6_compute(ref_tot, cand_tot):
    """totals: {path: cost}. Only the net sum counts."""
    paths = sorted(set(ref_tot) | set(cand_tot))
    delta = {p: round(cand_tot.get(p, 0) - ref_tot.get(p, 0), 4) for p in paths}
    net = round(sum(cand_tot.values()) - sum(ref_tot.values()), 4)
    shifted = [p for p in paths if delta[p] > 0] if net >= 0 and any(delta[p] < 0 for p in paths) else []
    return {"delta": delta, "net": net, "saving": net < 0, "shifted_to": shifted}


# ---------------------------------------------------------------- HB3: evaluator semantics across engines
def gen_terms(seed="PB-SEM", n=2000):
    r = random.Random(seed)
    U, B = sorted(RU), sorted(RB)
    def g(size):
        if size == 0:
            return "x"
        if r.random() < 0.5 or size == 1:
            return [r.choice(U), g(size - 1)]
        k = r.randrange(size)
        return [r.choice(B), g(k), g(size - 1 - k)]
    return [g(r.randint(1, 6)) for _ in range(n)]


def hb3():
    terms = gen_terms()
    inputs = list(range(21)) + [10 ** 5, 10 ** 7, 10 ** 14]
    tp = "/tmp/pb_terms.json"
    json.dump({"terms": [json.dumps(t) for t in terms], "inputs": inputs}, open(tp, "w"))
    tabs = {}
    for d, out in (("/home/claude/neumann/deploy/neumann_worker_ar43a", "/tmp/pb_sem_c29r.json"), (HERE, "/tmp/pb_sem_ar.json")):
        subprocess.run([sys.executable, os.path.join(HERE, "l3pb_sem.py"), d, tp, out], check=True, capture_output=True)
        tabs.update(json.load(open(out))["results"])
    tt = [tuple(t) if isinstance(t, list) else t for t in terms]
    def tupl(t):
        return t if isinstance(t, str) else tuple([t[0]] + [tupl(c) for c in t[1:]])
    ref = [[ref_ev(tupl(t), {"x": x}) for x in inputs] for t in terms]
    tabs["REFERENCE(per-node bound 1e15)"] = ref
    names = sorted(tabs)
    pair = {}
    classes = collections.defaultdict(collections.Counter)
    examples = {}
    for a, b in itertools.combinations(names, 2):
        d = c1_semantics(tabs[a], tabs[b], terms, inputs)
        pair[f"{a} | {b}"] = len(d)
        for e in d:
            ka = "int" if isinstance(e["a"], int) else str(e["a"])[:12]
            kb = "int" if isinstance(e["b"], int) else str(e["b"])[:12]
            cls = f"{ka}≠{kb}"
            classes[f"{a} | {b}"][cls] += 1
            examples.setdefault(f"{a} | {b} | {cls}", e)
    agree_terms = {n: sum(1 for i in range(len(terms)) if tabs[n][i] == ref[i]) for n in names}
    out = {"n_terms": len(terms), "inputs": inputs, "evaluators": names, "pair_mismatches": pair,
           "classes": {k: dict(v) for k, v in classes.items()}, "examples": examples, "terms_agreeing_with_reference": agree_terms}
    json.dump(out, open(os.path.join(PB, "hb3_semantics.json"), "w"), indent=1, default=str)
    for k, v in pair.items():
        print(f"{v:6d}  {k}  {dict(classes.get(k, {}))}")
    print("agree with reference (of", len(terms), "terms):", agree_terms)


# ---------------------------------------------------------------- HB2 self-test (identity + injected mutants)
def selftest():
    res = {}
    terms = gen_terms(n=300)
    inputs = list(range(21)) + [10 ** 7]
    def tupl(t):
        return t if isinstance(t, str) else tuple([t[0]] + [tupl(c) for c in t[1:]])
    T = [tupl(t) for t in terms]
    tab = lambda U, B: [[ref_ev(t, {"x": x}, U, B) for x in inputs] for t in T]
    base = tab(RU, RB)
    mutB = dict(RB, sub=lambda a, b: a - b if a - b >= 0 else a - b)            # m1: sub without truncation
    res["C1_identity"] = len(c1_semantics(base, tab(RU, RB), terms, inputs))
    res["C1_mutant_sub"] = len(c1_semantics(base, tab(RU, mutB), terms, inputs))
    # C2 on real frozen rows (AR58 REL ML)
    rows = json.load(open(os.path.join(HERE, "results/L3/ar58/runs/REL_ML.json")))["rows"]
    res["C2_identity"] = c2_capability(rows, rows)
    mut = [dict(r) for r in rows]
    iv = next(i for i, r in enumerate(mut) if r["verdict"] == "VERIFIED"); iu = next(i for i, r in enumerate(mut) if r["verdict"] == "UNSOLVED")
    mut[iv]["verdict"] = "UNSOLVED"; mut[iu]["verdict"] = "WRONG"                 # m3: one lost solve + one new wrong
    res["C2_mutant"] = c2_capability(rows, mut)
    # C3 on knowledge tables built from the reference evaluator
    K = {f"k{i}": {n: ref_ev(T[i], {"x": n}) for n in range(40)} for i in range(20)}
    K2 = {k: {n: (v if n <= 20 else None) for n, v in d.items()} for k, d in K.items()}  # m4: scope shrunk to n <= 20
    res["C3_identity"] = len(c3_scope(K, K)); res["C3_mutant_scope"] = len(c3_scope(K, K2))
    # C4: tasks whose minimal term uses dbl; an engine without dbl (m2: unsound pruning)
    r = random.Random("PB-C4")
    cases_ok, cases_mut = [], []
    xs = tuple(range(3, 15))
    for target in [("dbl", "x"), ("add", ("dbl", "x"), "x"), ("dbl", ("inc", "x")), ("sub", ("dbl", "x"), ("dec", "x"))]:
        ys = tuple(ref_ev(target, {"x": x}) for x in xs)
        m = ref_min_size({"x": xs}, ys, 4)
        cases_ok.append({"id": repr(target), "leaves": {"x": xs}, "ys": ys, "found": target if nops(target) == m else None, "explored": 4})
        mU = {k: v for k, v in RU.items() if k != "dbl"}
        alt = None
        for s in range(1, 5):
            if ref_min_size({"x": xs}, ys, s, mU, RB) is not None:
                alt = s; break
        cases_mut.append({"id": repr(target), "leaves": {"x": xs}, "ys": ys, "found": None if alt is None else _pad(alt), "explored": 4})
    res["C4_identity"] = c4_pruning([c for c in cases_ok if c["found"] is not None])[0]
    res["C4_mutant_no_dbl"] = c4_pruning(cases_mut)[0]
    # C5: a source added that consumes the budget of a task solved without it (m5)
    rows_without = [{"id": "t1", "verdict": "VERIFIED", "cpu": 3.0}, {"id": "t2", "verdict": "VERIFIED", "cpu": 1.0}]
    rows_with_same = [{"id": "t1", "verdict": "VERIFIED", "cpu": 5.0}, {"id": "t2", "verdict": "VERIFIED", "cpu": 1.2}]
    rows_with_mut = [{"id": "t1", "verdict": "UNSOLVED", "cpu": 20.0}, {"id": "t2", "verdict": "VERIFIED", "cpu": 1.2}]
    res["C5_identity"] = c5_budget(rows_without, rows_with_same, 20.0); res["C5_mutant"] = c5_budget(rows_without, rows_with_mut, 20.0)
    # C6: one path cheaper, another more expensive (m6)
    res["C6_identity"] = c6_compute({"search": 10, "verify": 1}, {"search": 10, "verify": 1})
    res["C6_mutant_shift"] = c6_compute({"search": 10, "verify": 1}, {"search": 6, "verify": 1, "supply": 5})
    spec = {"identity_zero": [res["C1_identity"] == 0, not any(res["C2_identity"][k] for k in ("lost", "new_wrong", "missing", "gained")),
                              res["C3_identity"] == 0, res["C4_identity"] == [], res["C5_identity"] == [], res["C6_identity"]["net"] == 0],
            "mutants_detected": [res["C1_mutant_sub"] > 0, bool(res["C2_mutant"]["lost"]) and bool(res["C2_mutant"]["new_wrong"]),
                                 res["C3_mutant_scope"] > 0, len(res["C4_mutant_no_dbl"]) > 0, len(res["C5_mutant"]) == 1 and res["C5_mutant"][0]["cap_reached"],
                                 (not res["C6_mutant_shift"]["saving"]) and res["C6_mutant_shift"]["shifted_to"] == ["supply"]]}
    spec["HB2_yes"] = all(spec["identity_zero"]) and all(spec["mutants_detected"])
    res["verdict"] = spec
    json.dump(res, open(os.path.join(PB, "hb2_selftest.json"), "w"), indent=1, default=str)
    print(json.dumps(spec))


def _pad(k):
    t = "x"
    for _ in range(k):
        t = ("inc", t)
    return t


# ---------------------------------------------------------------- HB1 / HB4 / HB5 analyses (read recorded outputs)
def hb1():
    out = {}
    A = os.path.join(PB, "ar58")
    def rows(f):
        return {r["id"]: (r["verdict"], r["struct"]) for r in json.load(open(os.path.join(A, f)))["rows"]}
    for mode, reps in (("cpu", (1, 2, 3)), ("wu", (1, 2))):
        R = [rows(f"ML_{mode}_{k}.json") for k in reps if os.path.exists(os.path.join(A, f"ML_{mode}_{k}.json"))]
        if len(R) < 2:
            continue
        ids = list(R[0])
        same_v = sum(1 for i in ids if len({r[i][0] for r in R}) == 1)
        same_s = sum(1 for i in ids if len({r[i] for r in R}) == 1)
        out[f"AR58_ML_{mode}"] = {"reps": len(R), "tasks": len(ids), "verdict_agreement": same_v, "verdict+structure_agreement": same_s,
                                  "flips": [i for i in ids if len({r[i][0] for r in R}) > 1], "solved_per_rep": [sum(r[i][0] == "VERIFIED" for i in ids) for r in R]}
    C = os.path.join(PB, "c29r")
    reps = sorted(d for d in os.listdir(C) if d.startswith("rep")) if os.path.isdir(C) else []
    sets = None
    tabs = []
    for d in reps:
        t = {}
        for f in sorted(os.listdir(os.path.join(C, d))):
            if f.endswith("_C29R.json"):
                for r in json.load(open(os.path.join(C, d, f))):
                    t[(r["set"], r["name"])] = r["verdict"]
        tabs.append(t)
    if len(tabs) >= 2:
        keys = set(tabs[0])
        for t in tabs[1:]:
            keys &= set(t)
        same = sum(1 for k in keys if len({t[k] for t in tabs}) == 1)
        out["C29R"] = {"reps": len(tabs), "tasks_common": len(keys), "verdict_agreement": same,
                       "flips": sorted(f"{k[0]}:{k[1]}" for k in keys if len({t[k] for t in tabs}) > 1)[:50],
                       "correct_per_rep": [sum(1 for k in keys if t[k] == "VERIFIED") for t in tabs],
                       "wrong_per_rep": [sum(1 for k in keys if t[k] == "WRONG") for t in tabs]}
    json.dump(out, open(os.path.join(PB, "hb1_reproducibility.json"), "w"), indent=1)
    print(json.dumps({k: {a: b for a, b in v.items() if a != "flips"} for k, v in out.items()}, indent=0))
    for k, v in out.items():
        print(k, "flips:", v["flips"][:20])


def hb4():
    A = os.path.join(PB, "ar58")
    out = {}
    for f in sorted(os.listdir(A)):
        if f.startswith("ML_") and f.endswith(".json"):
            d = json.load(open(os.path.join(A, f)))
            t = d["totals"]
            out[f[:-5]] = dict(t, rebuild_share=round(t["rebuild_cpu"] / t["enum_cpu"], 3) if t["enum_cpu"] else None,
                               after_first_share=round(1 - t["found_cpu_until_first"] / t["found_cpu"], 3) if t["found_cpu"] else None)
    C = os.path.join(PB, "c29r")
    for d in sorted(os.listdir(C)) if os.path.isdir(C) else []:
        agg = collections.Counter(); mx = 0.0; n = 0
        for f in os.listdir(os.path.join(C, d)):
            if not f.endswith("_C29R.json"):
                continue
            for r in json.load(open(os.path.join(C, d, f))):
                n += 1
                for k in ("process_cpu", "worker_task_cpu", "search_cpu", "score_cpu"):
                    try:
                        agg[k] += float(r.get(k) or 0)
                    except (TypeError, ValueError):
                        pass
                lv = r.get("levels") or {}
                if isinstance(lv, dict):
                    agg["levels_cpu"] += float(lv.get("cpu") or 0); agg["levels_redundant_cpu"] += float(lv.get("redundant_cpu") or 0)
                ev = r.get("evidence") or {}
                if isinstance(ev, dict):
                    for k, v in ev.items():
                        if k.startswith("cpu") and isinstance(v, (int, float)):
                            agg["evidence_" + k] += v
                ru = r.get("rusage") or {}
                if isinstance(ru, dict):
                    mx = max(mx, float(ru.get("maxrss_mb") or 0))
                agg["queries"] += int(r.get("queries") or 0)
        out[f"C29R_{d}"] = dict({k: round(v, 2) for k, v in agg.items()}, tasks=n, maxrss_mb_max=mx)
    json.dump(out, open(os.path.join(PB, "hb4_costs.json"), "w"), indent=1)
    print(json.dumps(out, indent=0))


def hb5():
    out = {}
    for s, arms in (("REL", ("STD", "NOLAYER", "FIX")), ("REV", ("STD", "FIX"))):
        ml = json.load(open(os.path.join(HERE, f"results/L3/ar58/runs/{s}_ML.json")))["rows"]
        for a in arms:
            other = json.load(open(os.path.join(HERE, f"results/L3/ar58/runs/{s}_{a}.json")))["rows"]
            out[f"{s}: {a} solved, ML not"] = c5_budget(other, ml, 20.0)
    json.dump(out, open(os.path.join(PB, "hb5_budget_interference.json"), "w"), indent=1)
    for k, v in out.items():
        print(k, len(v), [(x["id"], x["with"], x["cpu_with"], x["cap_reached"]) for x in v])


if __name__ == "__main__":
    if sys.argv[1] != "c4real":
        {"selftest": selftest, "hb3": hb3, "hb1": hb1, "hb4": hb4, "hb5": hb5}[sys.argv[1]]()


CACHE = {}


def c4real():
    """C4 on the frozen AR58 outputs: every top-level direct structure T[t] (no concept) of REL/REV STD and ML runs,
    reference minimum over the same leaves (x, r1, r2, r3 on the fit table), max 4 operations."""
    st = json.load(open(os.path.join(HERE, "results/L3/ar58/streams.json")))
    out = {}
    for s in ("REL", "REV"):
        tasks = {o["id"]: o for o in st[s]}
        for arm in ("STD", "ML", "FIX"):
            rows = json.load(open(os.path.join(HERE, f"results/L3/ar58/runs/{s}_{arm}.json")))["rows"]
            cases = []
            for r in rows:
                o = tasks[r["id"]]
                tab = {o["offset"] + j: o["terms"][j] for j in range(16)}
                xs = [n for n in sorted(tab) if n - 3 in tab]
                leaves = {"x": tuple(xs), "r1": tuple(tab[n - 1] for n in xs), "r2": tuple(tab[n - 2] for n in xs), "r3": tuple(tab[n - 3] for n in xs)}
                ys = tuple(tab[n] for n in xs)
                f = None
                if r["struct"] and r["struct"].startswith("T[") and ", z=" not in r["struct"]:
                    f = ast.literal_eval(r["struct"][2:-1])
                elif r["struct"]:
                    continue                                            # residual / concept structures: not a direct search result
                cases.append({"id": r["id"], "leaves": leaves, "ys": ys, "found": f, "explored": 2})
            d, checked = [], 0
            for c in cases:
                key = (c["id"], c["ys"])
                lim = 2 if c["found"] is None else min(nops(c["found"]) - 1, 3)
                if lim < 0:
                    continue
                if (key, lim) not in CACHE:
                    CACHE[(key, lim)] = ref_min_size(c["leaves"], c["ys"], lim)
                m = CACHE[(key, lim)]
                checked += 1
                if m is not None:
                    d.append({"id": c["id"], "kind": "missed" if c["found"] is None else "not_minimal", "ref_min": m,
                              "engine": None if c["found"] is None else nops(c["found"])})
            out[f"{s}/{arm}"] = {"checked": checked, "limit": "found: smaller term searched up to min(size-1, 3); not found: up to 2", "differences": d}
    json.dump(out, open(os.path.join(PB, "c4_real_ar58.json"), "w"), indent=1, default=str)
    for k, v in out.items():
        print(k, v["checked"], v["differences"])


if __name__ == "__main__" and sys.argv[1] == "c4real":
    c4real()
