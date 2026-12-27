"""LOOP-3 RI v2.1 (dev) -- implements results/LOOP3/RI_V21_DEV_CONTRACT.md (frozen before running).
Copied from loop3_ri2.py (kept as run for v2).

Conditions: Ra, Da, RI1, RI2, RI2m (RI2 without the learned decomposition procedure), ORC (rel only, diagnostic).
Engine shared by all: fixed forward solver (target checked before observational-equivalence pruning), relational stage
R (same fix), verified solutions become operators WITH dependency tracking, active experiments (16 beyond-distribution
+ 1 hypothesis-distinguishing + 4 boundary queries, all counted), 2 GiB memory cap, independent audit at the end.
"""
import json, sys, time, random, resource
import loop2, loop3, loop3_dev, loop3_suite as S, loop3_seed as SS
from loop2 import safe, verify
from loop3_ri import closure_pool, base_size, DIVERSE, N_DIVERSE

loop2.solve = lambda task, voc, inv, b, cs: SS.solve_seeded(task, voc, inv, b, cs, [])   # fixed solver for everyone
Q, QB = 16, 4
LOCAL_K, N_Z, B_Z = 5, 12, 30000
EVIDENCE_BUDGET = 240000
BOUNDARY = {"rel": lambda r: S._rand_rel(r, 1, 2), "nat": lambda r: r.randrange(0, 4),
            "list": lambda r: tuple(r.randrange(4) for _ in range(r.randint(0, 2)))}
KINDS = ("closure", "dproposal", "learned")
N_SING = 8


def minimal_inputs(dom):
    if dom == "rel":
        return S._universe_rel(2)
    if dom == "nat":
        return list(range(0, 21))
    out, fr = [()], [()]
    for _ in range(3):
        fr = [t + (s_,) for t in fr for s_ in range(4)]
        out += fr
    return out


def singular_pool(dom, seed):
    """structural singularities, found by the system itself: inputs that are fixed points of one of the substrate's own
    unary operators (op(u) == u), among 2,000 diverse candidates. No domain rule."""
    r = random.Random(f"{seed}:sing")
    cands = [DIVERSE[dom](r) for _ in range(2000)]
    out = []
    for u in cands:
        for f in loop2.DOM["U"].values():
            try:
                if f(u) == u:
                    out.append(u); break
            except Exception:
                pass
    return out


def fix_names(p, out):
    if p == "x":
        return out
    if isinstance(p[0], str) and (p[0].startswith("fix[")):
        out.add(p[0])
    for c in (p[2:] if p[0] in ("I", "H") else p[1:]):
        fix_names(c, out)
    return out


def audit_inputs(dom, seed):
    """independent audit, disjoint from the minimal inputs the learner queries"""
    r = random.Random(f"{seed}:audit")
    if dom == "nat":
        return list(range(21, 20001)) + [r.randrange(20001, 10 ** 6) for _ in range(30)]
    if dom == "rel":
        return [(3, m) for m in range(1 << 9)] + [S._rand_rel(r, 11, 14) for _ in range(30)]
    out, fr = [], [()]
    for k in range(6):
        fr = [t + (s_,) for t in fr for s_ in range(4)]
        if k >= 3:
            out += fr
    return out + [tuple(r.randrange(4) for _ in range(r.randint(20, 30))) for _ in range(30)]


def run(cond, dom, seed, suite_commit, cycles=12, budget=30000, cap=480000, log=print):
    loop3.set_dom(dom)
    fams = S.families(dom, "dev", suite_commit)
    spec = loop2.DOM
    refs = [S.FAMILIES[dom][f] for f in fams]
    tasks = [S.make_task(spec, refs[i], f"{seed}:{f}") for i, f in enumerate(fams)]
    rp = random.Random(f"{seed}:probe")
    probes = [spec["inp"]["probe"](rp) for _ in range(30)]
    rs = random.Random(f"{seed}:stress")
    TIER = {"rel": lambda r, n: S._rand_rel(r, n, n, r.choice([1.0 / n, 2.0 / n, 0.1])),
            "nat": lambda r, n: r.randrange(n // 2, n), "list": lambda r, n: tuple(r.randrange(4) for _ in range(n))}
    SIZES = {"rel": (6, 12, 24, 40), "nat": (10 ** 2, 10 ** 3, 10 ** 4, 10 ** 5), "list": (8, 16, 32, 48)}
    tiers = [[TIER[dom](rs, n) for _ in range(3)] for n in SIZES[dom]]
    rq = random.Random(f"{seed}:query")
    rd = random.Random(f"{seed}:diverse")
    diverse = [DIVERSE[dom](rd) for _ in range(N_DIVERSE)]
    inv, origin, vocab = [], [], list(spec["U"])
    beh = {tuple(safe((op, "x"), p, inv) for p in probes) for op in spec["U"]} | {tuple(probes)}
    solved, hist, fixreg = {}, [], {}
    evidence, revoked = set(), {}
    q = {"n": 0}
    caught = {}
    snapshot = {}
    win_pos, uses_by, promoted, pending = {}, {}, set(), []
    meta = {k: [0, 0] for k in KINDS}                 # learned decomposition procedure: kind -> [successes, tries]
    via_inter = {}
    invs = loop2.Inverses()
    loop2.bidir_stage = loop3_dev.bidir_stage_R
    oracle_seed = None
    if cond == "ORC":
        loop2.UNARY["oracle_tc"] = S._tc
        oracle_seed = ("oracle_tc", "x")

    def add_op(prog, kind, **kw):
        b = tuple(safe(prog, p, inv) for p in probes)
        if b in beh or all(v is None for v in b):
            return None
        beh.add(b); inv.append(prog); origin.append(dict(kind=kind, **kw)); vocab.append(("I", len(inv) - 1))
        return len(inv) - 1

    def register_solution(i, prog):
        deps = fix_names(prog, set()) - promoted
        if deps:
            pending.append((i, prog, deps))
        else:
            add_op(prog, "solution", task=fams[i])
        for n in fix_names(prog, set()):
            uses_by.setdefault(n, set()).add(fams[i])

    def promote():
        for n, ts in list(uses_by.items()):
            if len(ts) >= 2 and n not in promoted:
                promoted.add(n)
                add_op((n, "x"), "promoted_structure", tasks=sorted(ts))
        for item in list(pending):
            i, prog, deps = item
            if deps <= promoted:
                pending.remove(item)
                add_op(prog, "solution", task=fams[i])

    def alternative(i, prog, voc_extra, nodes_cap=60000):
        tr = tasks[i]["train"]; dv = diverse[:16]
        xs = [x for x, _ in tr] + dv; n_tr = len(tr)
        target = tuple(y for _, y in tr)
        pd = tuple(safe(prog, u, inv) for u in dv)
        big = loop2.DOM["big"]
        bank = {0: [("x", tuple(xs))]}; seen = {tuple(xs)}; nodes = 0
        voc = vocab + list(voc_extra)
        for sz in range(1, 9):
            cur = []
            for op in voc:
                for p, v in bank[sz - 1]:
                    nodes += 1
                    nv = []
                    for a in v:
                        b = safe((op[0], op[1], "x") if isinstance(op, tuple) else (op, "x"), a, inv)
                        if b is None:
                            nv = None; break
                        nv.append(b)
                    if nv is None:
                        continue
                    nv = tuple(nv)
                    qq = (op[0], op[1], p) if isinstance(op, tuple) else (op, p)
                    if nv[:n_tr] == target and nv[n_tr:] != pd and verify(qq, tasks[i], inv):
                        k = next(j for j in range(len(dv)) if nv[n_tr + j] != pd[j])
                        return qq, dv[k]
                    if nv in seen:
                        continue
                    seen.add(nv); cur.append((qq, nv))
                    if nodes >= nodes_cap:
                        return None, None
            for op in loop2.BINARY:
                for s1 in range(0, sz):
                    for p, v in bank[s1]:
                        for r_, w in bank[sz - 1 - s1]:
                            nodes += 1
                            try:
                                nv = tuple(loop2.BINARY[op](a, b) for a, b in zip(v, w))
                            except Exception:
                                continue
                            if any(t is None or big(t) for t in nv):
                                continue
                            qq = (op, p, r_)
                            if nv[:n_tr] == target and nv[n_tr:] != pd and verify(qq, tasks[i], inv):
                                k = next(j for j in range(len(dv)) if nv[n_tr + j] != pd[j])
                                return qq, dv[k]
                            if nv in seen:
                                continue
                            seen.add(nv); cur.append((qq, nv))
                            if nodes >= nodes_cap:
                                return None, None
            bank[sz] = cur
        return None, None

    observed = [dict() for _ in tasks]               # per-task query cache: an input already observed is not re-asked
    MIN = minimal_inputs(dom)
    SING = singular_pool(dom, seed)

    def ask(i, u):
        if u in observed[i]:
            q["cache_hits"] = q.get("cache_hits", 0) + 1
            return observed[i][u]
        try:
            y = refs[i](u)
        except Exception:
            return None
        q["n"] += 1
        observed[i][u] = y
        tasks[i]["train"] = tasks[i]["train"] + [(u, y)]
        return y

    def experiment(i, prog, voc_extra=()):
        alt, u = alternative(i, prog, voc_extra)
        if alt is not None:
            y = ask(i, u)
            if y is not None and safe(prog, u, inv) != y:
                revoked[fams[i]] = revoked.get(fams[i], 0) + 1; evidence.add(i)
                if safe(alt, u, inv) == y and verify(alt, tasks[i], inv):
                    prog = alt
                else:
                    return None
        bad = False
        layer = [("minimal", u) for u in MIN] + [("singular", u) for u in rq.sample(SING, min(N_SING, len(SING)))] + \
                [("scale", DIVERSE[dom](rq)) for _ in range(Q)]
        for name, u in layer:
            y = ask(i, u)
            if y is not None and safe(prog, u, inv) != y:
                bad = True
                caught[name] = caught.get(name, 0) + 1
        if bad:
            revoked[fams[i]] = revoked.get(fams[i], 0) + 1; evidence.add(i)
            return None
        return prog

    for cyc in range(cycles):
        t0 = time.process_time()
        extra_task = {}
        if cond in ("Da", "RI1", "RI2", "RI2m", "ORC"):
            cands = loop3.small_programs(vocab, inv, probes)
            for i, t in enumerate(tasks):
                if i not in solved:
                    extra_task[i] = [loop3.register_fix(g, inv, fixreg) for g in cands
                                     if all(safe(g, y, inv) == y for _, y in t["train"])
                                     and any(safe(g, x, inv) != x for x, _ in t["train"])]
        pool, window = [], {}
        if cond in ("RI1", "RI2", "RI2m", "ORC"):
            pool = closure_pool(vocab, inv, tiers, fixreg)
            for i in evidence:
                if i not in solved and pool:
                    w = win_pos.get(i, 0) % len(pool)
                    window[i] = pool[w:w + LOCAL_K]; win_pos[i] = w + LOCAL_K
                    extra_task[i] = extra_task.get(i, []) + window[i]
        allx = {n for v in extra_task.values() for n in v} | set(pool)
        cs = {op: 2 for op in vocab + list(loop2.BINARY) + list(allx) + (["oracle_tc"] if oracle_seed else [])}

        def alt_extra(i):
            return list(extra_task.get(i, [])) + (list(window.get(i, pool[:LOCAL_K])) if cond != "Ra" and cond != "Da" else [])

        cyc_solved, nodes_c = [], 0
        for i, t in enumerate(tasks):
            if i in solved:
                continue
            prog, nodes = loop2.solve(t, vocab + extra_task.get(i, []), inv, budget, cs)
            nodes_c += nodes
            if prog is not None:
                prog = experiment(i, prog, alt_extra(i))
                if prog is not None:
                    solved[i] = {"cycle": cyc, "via": "forward", "prog": prog}; cyc_solved.append(i)
        uns = [i for i in range(len(tasks)) if i not in solved]
        matches, _, nb = loop2.bidir_stage(tasks, uns, vocab, inv, invs, min(budget, loop2.POOL_CAP), cs)
        nodes_c += nb
        for i, full, c in matches:
            full = experiment(i, full, alt_extra(i))
            if full is not None:
                solved[i] = {"cycle": cyc, "via": "bidir", "prog": full}; cyc_solved.append(i)
        # ---- RI2: intermediate-goal formation for evidence tasks still unsolved
        if cond in ("RI2", "RI2m", "ORC"):
            for i in sorted(evidence | (set(range(len(tasks))) if cond == "ORC" else set())):
                if i in solved:
                    continue
                cands = [((n, "x"), "closure") for n in pool] + \
                        [((n, "x"), "dproposal") for n in extra_task.get(i, []) if n not in pool] + \
                        [(("I", k, "x"), "learned") for k in range(len(inv))]
                if cond == "RI2":
                    key = lambda c: (-(meta[c[1]][0] + 1) / (meta[c[1]][1] + 2), base_size(c[0], inv), repr(c[0]))
                else:
                    key = lambda c: (base_size(c[0], inv), repr(c[0]))
                cands = sorted(cands, key=key)[:N_Z]
                if oracle_seed:
                    cands = [(oracle_seed, "oracle")] + cands
                for s, kind in cands:
                    prog, nodes = SS.solve_seeded(tasks[i], vocab + extra_task.get(i, []), inv, B_Z, cs, [s])
                    nodes_c += nodes
                    if kind in meta:
                        meta[kind][1] += 1
                    if prog is None:
                        continue
                    prog = experiment(i, prog, alt_extra(i))
                    if prog is None:
                        continue
                    if kind in meta:
                        meta[kind][0] += 1
                    solved[i] = {"cycle": cyc, "via": "intermediate", "prog": prog, "intermediate": repr(s),
                                 "kind": kind}
                    # state just before the discovery (for the causal ablation)
                    snapshot[i] = (list(vocab), list(inv), {"train": list(tasks[i]["train"]), "test": tasks[i]["test"],
                                   "valid": tasks[i]["valid"], "final": tasks[i]["final"]},
                                   list(extra_task.get(i, [])), set(allx))
                    via_inter[i] = s; cyc_solved.append(i)
                    break
        for i in cyc_solved:
            register_solution(i, solved[i]["prog"])
        promote()
        for i in range(len(tasks)):
            if i not in solved and budget >= EVIDENCE_BUDGET:
                evidence.add(i)
        cpu = time.process_time() - t0
        hist.append({"cycle": cyc, "solved_now": [fams[i] for i in cyc_solved], "nodes": nodes_c, "cpu": round(cpu, 2),
                     "vocab": len(vocab), "pool": len(pool), "queries": q["n"], "budget": budget,
                     "total": len(solved), "meta": {k: list(v) for k, v in meta.items()}})
        log(f"{cond} {dom} {seed} c{cyc}: +{len(cyc_solved)} {[fams[i] for i in cyc_solved]} total {len(solved)}/"
            f"{len(tasks)} cpu {cpu:.1f}s vocab {len(vocab)} pool {len(pool)} q {q['n']} revoked "
            f"{sum(revoked.values())} promoted {len(promoted)} pending {len(pending)} meta {meta}")
        if len(solved) == len(tasks):
            break
        if not cyc_solved:
            if budget >= cap:
                break
            budget = min(cap, budget * 2)
    # ---- causal ablation from the state just before each intermediate discovery (contract 3), audited
    t0 = time.process_time()
    A = audit_inputs(dom, seed)

    def audited(prog, i, inv_):
        if not all(safe(prog, x, inv_) == y for x, y in tasks[i]["final"]):
            return False
        for u in A:
            try:
                yy = refs[i](u)
            except Exception:
                continue
            if safe(prog, u, inv_) != yy:
                return False
        return True

    abl = {}
    for i, s_ in via_inter.items():
        voc0, inv0, task0, ex0, allx0 = snapshot[i]
        voc = voc0 + ex0
        cs_a = {op: 2 for op in voc + list(loop2.BINARY) + list(allx0)}
        prog, _ = loop2.solve(task0, voc, inv0, cap, cs_a)
        abl[fams[i]] = {"intermediate": repr(s_), "resolved_without": prog is not None,
                        "resolved_without_audited": prog is not None and audited(prog, i, inv0)}
    abl_cpu = time.process_time() - t0
    # ---- final judge and independent audit (never seen by the learner)
    t0 = time.process_time()
    for i, v in solved.items():
        v["final_exact"] = all(safe(v["prog"], x, inv) == y for x, y in tasks[i]["final"])
        bad = None
        for u in A:
            try:
                yy = refs[i](u)
            except Exception:
                continue
            if safe(v["prog"], u, inv) != yy:
                bad = u; break
        v["audit_exact"] = v["final_exact"] and bad is None
        v["audit_counterexample"] = repr(bad)[:120] if bad is not None else None
        v["prog"] = repr(v["prog"])
    judge_cpu = time.process_time() - t0
    unknown = {}
    for i in range(len(tasks)):
        if i in solved:
            continue
        unknown[fams[i]] = "revoked" if fams[i] in revoked else ("search_exhausted" if budget >= cap else "undetermined")
    return {"unknown_causes": unknown, "caught_by_layer": caught, "cache_entries": sum(map(len, observed)),
            "cache_hits": q.get("cache_hits", 0), "cond": cond, "domain": dom, "seed": seed, "families": fams, "status": "ok",
            "solved": {fams[i]: v for i, v in solved.items()}, "hist": hist, "queries": q["n"], "revoked": revoked,
            "promoted": sorted(promoted), "pending": [(fams[i], repr(p)[:80]) for i, p, _ in pending],
            "uses_by": {k: sorted(v) for k, v in uses_by.items()}, "meta": meta, "ablation": abl,
            "cpu": round(sum(h["cpu"] for h in hist), 2), "ablation_cpu": round(abl_cpu, 2),
            "judge_cpu": round(judge_cpu, 2), "ops": [repr(p) for p in inv], "origin": origin,
            "maxrss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)}


if __name__ == "__main__":
    cond, dom, seed, out = sys.argv[1:5]
    resource.setrlimit(resource.RLIMIT_AS, (2 * 2 ** 30, 2 * 2 ** 30))
    sc = open(__file__.replace("loop3_ri21.py", "results/LOOP3_SUITE_COMMIT.txt")).read().strip().split("=")[1]
    t0 = time.process_time()
    try:
        res = run(cond, dom, seed, sc, log=lambda s: print(s, flush=True))
    except MemoryError:
        res = {"cond": cond, "domain": dom, "seed": seed, "status": "OOM", "cpu": round(time.process_time() - t0, 2),
               "unknown_causes": "resource"}
        print("OOM", flush=True)
    json.dump(res, open(out, "w"), default=str)
