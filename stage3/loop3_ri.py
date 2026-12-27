"""LOOP-3 RI v1 (dev): selection by evidence, formation separated from use (design chat 2026-12-08).

All conditions share the same engine: forward solver + relational stage (R) + solutions become operators (L). They
differ only in access to the generic construct fix(g) and in how structures are chosen:
  Ra   no fix                                    FXa  fix(g) for every g (|g|<=3) in the GLOBAL vocabulary
  Da   fix(g) proposed per task by deduction (g fixes all outputs, moves an input; lambda^2-style; baseline)
  RIa  Da + evidence-driven local structures + promotion:
       1. evidence of a missing structure: the task's accepted solution fails an experiment (Active), or the task stays
          unsolved after the budget reached EVIDENCE_BUDGET
       2. local hypotheses: closures from the substrate's own dynamics (fix(g) that truly converges on fresh unlabeled
          inputs, needs > 2 steps, and agrees with no step-free program of size <= 3 there) -- added ONLY to the
          vocabulary of tasks carrying evidence
       3. promotion: a local structure enters the global vocabulary only after it appears in accepted solutions of >= 2
          different tasks
  RIp  RIa without experiments (evidence only from budget exhaustion)
Active mode (Ra, FXa, Da, RIa): every accepted solution is checked by querying the phenomenon on Q inputs just above
the validation range and below the final judge's range; a failure revokes the solution (degraded mode: back to
UNKNOWN), and the queried pairs join the task's observations. Every query is counted. The final range is never queried.
"""
import json, sys, time, random
import loop2, loop3, loop3_dev, loop3_suite as S
from loop2 import safe, verify

Q = 16
EVIDENCE_BUDGET = 240000
LOCAL_CAP = 30
LOCAL_K = 5        # hypotheses offered to an evidence task per cycle, in prior (MDL) order; the window advances
DIVERSE = {"rel": lambda r: S._rand_rel(r, 3, 10, r.choice([0.05, 0.1, 0.15, 0.25, 0.4])),
           "nat": lambda r: r.randrange(0, 1500),
           "list": lambda r: tuple(r.randrange(4) for _ in range(r.randint(0, 20)))}
N_DIVERSE = 300
QUERY = {"rel": lambda r: S._rand_rel(r, 10, 10),
         "nat": lambda r: r.randrange(1001, 1500),
         "list": lambda r: tuple(r.randrange(4) for _ in range(r.randint(19, 20)))}


def base_size(p, inv):
    """description length in base operators (learned operators expanded): the MDL prior used to rank hypotheses"""
    if p == "x":
        return 0
    if p[0] == "I":
        return base_size(inv[p[1]], inv) + base_size(p[2], inv)
    return 1 + sum(base_size(c, inv) for c in p[1:])


def closure_pool(vocab, inv, tiers, fixreg):
    """local structure hypotheses from the substrate's own dynamics. A step g yields a closure fix(g) worth
    hypothesising only if fix(g) truly converges on every unlabeled tier input AND the number of steps it needs grows
    with input size (unbounded: no fixed composition of g can equal it). Ranked by description length in base
    operators (MDL), capped at LOCAL_CAP. tiers: list of input lists, smallest sizes first."""
    flat = [u for t in tiers for u in t]
    firsto = sorted(loop3.small_programs(vocab, inv, flat[:12]), key=lambda g: (base_size(g, inv), repr(g)))
    op_beh = {tuple(safe(("I", k, "x"), u, inv) for u in flat) for k in range(len(inv))}
    pool, seen = [], set()
    for g in firsto:
        steps_by_tier, outs = [], []
        for tier in tiers:
            mx = 0
            for u in tier:
                v, w = u, None
                for st in range(loop3.FIX_STEPS):
                    w = safe(g, v, inv)
                    if w is None or w == v:
                        break
                    v = w
                if w is None or safe(g, v, inv) != v:
                    mx = None; break
                outs.append(v); mx = max(mx, st)
            if mx is None:
                steps_by_tier = None; break
            steps_by_tier.append(mx)
        if steps_by_tier is None or steps_by_tier[-1] <= steps_by_tier[0]:
            continue
        b = tuple(outs)
        if b in seen or b in op_beh:
            continue
        seen.add(b)
        pool.append(loop3.register_fix(g, inv, fixreg))
        if len(pool) >= LOCAL_CAP:
            break
    return pool


def uses(prog, names):
    if prog == "x":
        return set()
    out = {prog[0]} & names if isinstance(prog[0], str) else set()
    for c in (prog[2:] if prog[0] in ("I", "H") else prog[1:]):
        out |= uses(c, names)
    return out


def run(cond, dom, seed, which="dev", suite_commit=None, cycles=12, budget=30000, cap=480000, log=print):
    active = cond.endswith("a")
    loop3.set_dom(dom)
    fams = S.families(dom, which, suite_commit)
    spec = loop2.DOM
    refs = [S.FAMILIES[dom][f] for f in fams]
    tasks = [S.make_task(spec, refs[i], f"{seed}:{f}") for i, f in enumerate(fams)]
    rp = random.Random(f"{seed}:probe")
    probes = [spec["inp"]["probe"](rp) for _ in range(30)]
    rs = random.Random(f"{seed}:stress")
    # unlabeled inputs at geometrically growing sizes, densities spanning orders of magnitude (never observations of
    # the phenomenon, so any size): used to judge whether a construction is unbounded
    TIER = {"rel": lambda r, n: S._rand_rel(r, n, n, r.choice([1.0 / n, 2.0 / n, 0.1])),
            "nat": lambda r, n: r.randrange(n // 2, n),
            "list": lambda r, n: tuple(r.randrange(4) for _ in range(n))}
    SIZES = {"rel": (6, 12, 24, 40), "nat": (10 ** 2, 10 ** 3, 10 ** 4, 10 ** 5), "list": (8, 16, 32, 48)}
    tiers = [[TIER[dom](rs, n) for _ in range(3)] for n in SIZES[dom]]
    stress = [u for t in tiers for u in t]
    rq = random.Random(f"{seed}:query")
    inv, origin, vocab = [], [], list(spec["U"])
    beh = {tuple(safe((op, "x"), p, inv) for p in probes) for op in spec["U"]} | {tuple(probes)}
    solved, hist, fixreg = {}, [], {}
    evidence, revoked = set(), {}
    queries = 0
    local_use = {}                                                   # local structure -> tasks whose solution used it
    win_pos = {}
    promoted = []
    invs = loop2.Inverses()
    loop2.bidir_stage = loop3_dev.bidir_stage_R

    def add_op(prog, kind, **kw):
        b = tuple(safe(prog, p, inv) for p in probes)
        if b in beh or all(v is None for v in b):
            return None
        beh.add(b); inv.append(prog); origin.append(dict(kind=kind, **kw)); vocab.append(("I", len(inv) - 1))
        return len(inv) - 1

    rd = random.Random(f"{seed}:diverse")
    diverse = [DIVERSE[dom](rd) for _ in range(N_DIVERSE)]          # candidate experiment inputs (unlabeled)

    def alternative(i, prog, voc_extra, nodes_cap=60000):
        """version-space exploration: bottom-up enumeration whose observational equivalence runs over the training
        inputs PLUS 16 unlabeled diverse inputs, so programs that agree on the data but differ elsewhere stay distinct.
        Returns the first verified program that disagrees with prog on a diverse input, and that input."""
        tr = tasks[i]["train"]
        dv = diverse[:16]
        xs = [x for x, _ in tr] + dv
        n_tr = len(tr)
        target = tuple(y for _, y in tr)
        pd = tuple(safe(prog, u, inv) for u in dv)
        big = loop2.DOM["big"]
        bank = {0: [("x", tuple(xs))]}
        seen = {tuple(xs)}
        nodes = 0
        voc = vocab + list(voc_extra)
        for sz in range(1, 9):
            cur = []
            for op in voc:
                for p, v in bank[sz - 1]:
                    nv = []
                    for a in v:
                        b = safe((op[0], op[1], "x") if isinstance(op, tuple) else (op, "x"), a, inv)
                        if b is None:
                            nv = None; break
                        nv.append(b)
                    nodes += 1
                    if nv is None:
                        continue
                    nv = tuple(nv)
                    if nv in seen:
                        continue
                    seen.add(nv)
                    q = (op[0], op[1], p) if isinstance(op, tuple) else (op, p)
                    cur.append((q, nv))
                    if nv[:n_tr] == target and nv[n_tr:] != pd and verify(q, tasks[i], inv):
                        k = next(j for j in range(len(dv)) if nv[n_tr + j] != pd[j])
                        return q, dv[k]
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
                            if any(t is None or big(t) for t in nv) or nv in seen:
                                continue
                            seen.add(nv)
                            q = (op, p, r_)
                            cur.append((q, nv))
                            if nv[:n_tr] == target and nv[n_tr:] != pd and verify(q, tasks[i], inv):
                                k = next(j for j in range(len(dv)) if nv[n_tr + j] != pd[j])
                                return q, dv[k]
                            if nodes >= nodes_cap:
                                return None, None
            bank[sz] = cur
        return None, None

    def experiment(i, prog, voc_extra=()):
        """random checks plus, when a competing hypothesis exists, one query where the two disagree; returns the
        surviving program (prog, the alternative, or None)"""
        nonlocal queries
        if not active:
            return prog
        alt, u = alternative(i, prog, voc_extra)
        if alt is not None:
            try:
                y = refs[i](u)
                queries += 1
                tasks[i]["train"] = tasks[i]["train"] + [(u, y)]
                if safe(prog, u, inv) != y:
                    revoked[fams[i]] = revoked.get(fams[i], 0) + 1
                    evidence.add(i)
                    if safe(alt, u, inv) == y and verify(alt, tasks[i], inv):
                        prog = alt
                    else:
                        return None
            except Exception:
                pass
        pairs = []
        for _ in range(Q):
            u = DIVERSE[dom](rq)          # experiments explore beyond the distribution of the given data
            try:
                y = refs[i](u)
            except Exception:
                continue
            queries += 1
            pairs.append((u, y))
        bad = [(u, y) for u, y in pairs if safe(prog, u, inv) != y]
        tasks[i]["train"] = tasks[i]["train"] + pairs                 # observations grow (counterexamples included)
        if bad:
            revoked[fams[i]] = revoked.get(fams[i], 0) + 1
            evidence.add(i)
            return None
        return prog

    for cyc in range(cycles):
        t0 = time.process_time()
        extra_all, extra_task = [], {}
        if cond == "FXa":
            for g in loop3.small_programs(vocab, inv, probes):
                extra_all.append(loop3.register_fix(g, inv, fixreg))
        if cond in ("Da", "RIa", "RIp"):
            cands = loop3.small_programs(vocab, inv, probes)
            for i, t in enumerate(tasks):
                if i in solved:
                    continue
                extra_task[i] = [loop3.register_fix(g, inv, fixreg) for g in cands
                                 if all(safe(g, y, inv) == y for _, y in t["train"])
                                 and any(safe(g, x, inv) != x for x, _ in t["train"])]
        pool = []
        window = {}
        if cond in ("RIa", "RIp") and any(i not in solved for i in evidence):
            pool = closure_pool(vocab, inv, tiers, fixreg)
            for i in evidence:
                if i not in solved and pool:
                    w = win_pos.get(i, 0) % len(pool)
                    window[i] = pool[w:w + LOCAL_K]
                    win_pos[i] = w + LOCAL_K
                    extra_task[i] = extra_task.get(i, []) + window[i]   # local use only, a few at a time
        if cond in ("RIa",) and not pool:
            pool = closure_pool(vocab, inv, tiers, fixreg)            # local hypotheses (used only for competition)

        def alt_extra(i, _pool=pool):
            if cond == "RIa":
                return list(extra_task.get(i, [])) + list(window.get(i, _pool[:LOCAL_K]))
            return list(extra_all) + list(extra_task.get(i, []))
        allx = set(extra_all) | {n for v in extra_task.values() for n in v} | set(pool)
        cs = {op: 2 for op in vocab + list(loop2.BINARY) + list(allx)}
        cyc_solved = []
        nodes_c = 0
        for i, t in enumerate(tasks):
            if i in solved:
                continue
            prog, nodes = loop2.solve(t, vocab + extra_all + extra_task.get(i, []), inv, budget, cs)
            nodes_c += nodes
            if prog is not None:
                prog = experiment(i, prog, alt_extra(i))
                if prog is not None:
                    solved[i] = {"cycle": cyc, "via": "forward", "prog": prog}
                    cyc_solved.append(i)
        uns = [i for i in range(len(tasks)) if i not in solved]
        matches, _, nb = loop2.bidir_stage(tasks, uns, vocab, inv, invs, min(budget, loop2.POOL_CAP), cs)
        nodes_c += nb
        for i, full, c in matches:
            full = experiment(i, full, alt_extra(i))
            if full is not None:
                solved[i] = {"cycle": cyc, "via": "bidir", "prog": full}
                cyc_solved.append(i)
        names = set(pool)
        for i in cyc_solved:
            for n in uses(solved[i]["prog"], names):
                local_use.setdefault(n, set()).add(fams[i])
        for n, ts in local_use.items():                                  # promotion: >= 2 different tasks
            if len(ts) >= 2 and n not in promoted:
                k = add_op((n, "x"), "promoted_structure", tasks=sorted(ts), cycle=cyc)
                promoted.append(n)
        for i in cyc_solved:
            add_op(solved[i]["prog"], "solution", task=fams[i])
        if not active and cond == "RIp":
            pass
        for i in range(len(tasks)):
            if i not in solved and budget >= EVIDENCE_BUDGET:
                evidence.add(i)
        cpu = time.process_time() - t0
        hist.append({"cycle": cyc, "solved_now": [fams[i] for i in cyc_solved], "nodes": nodes_c, "cpu": round(cpu, 2),
                     "vocab": len(vocab), "extra_all": len(extra_all), "pool": len(pool),
                     "evidence": sorted(fams[i] for i in evidence if i not in solved), "queries": queries,
                     "budget": budget, "total": len(solved)})
        log(f"{cond} {dom} {seed} c{cyc}: +{len(cyc_solved)} {[fams[i] for i in cyc_solved]} total {len(solved)}/"
            f"{len(tasks)} cpu {cpu:.1f}s vocab {len(vocab)} pool {len(pool)} queries {queries} "
            f"revoked {sum(revoked.values())} promoted {len(promoted)}")
        if len(solved) == len(tasks):
            break
        if not cyc_solved:
            if budget >= cap:
                break
            budget = min(cap, budget * 2)
    t0 = time.process_time()
    for i, v in solved.items():
        v["final_exact"] = all(safe(v["prog"], x, inv) == y for x, y in tasks[i]["final"])
        v["prog"] = repr(v["prog"])
    judge_cpu = time.process_time() - t0
    return {"cond": cond, "domain": dom, "seed": seed, "families": fams,
            "solved": {fams[i]: v for i, v in solved.items()}, "hist": hist, "queries": queries,
            "revoked": revoked, "promoted": promoted, "local_use": {k: sorted(v) for k, v in local_use.items()},
            "cpu": round(sum(h["cpu"] for h in hist), 2), "judge_cpu": round(judge_cpu, 2),
            "ops": [repr(p) for p in inv], "origin": origin}


if __name__ == "__main__":
    cond, dom, seed, out = sys.argv[1:5]
    sc = open(__file__.replace("loop3_ri.py", "results/LOOP3_SUITE_COMMIT.txt")).read().strip().split("=")[1]
    res = run(cond, dom, seed, "dev", sc, log=lambda s: print(s, flush=True))
    json.dump(res, open(out, "w"), default=str)
