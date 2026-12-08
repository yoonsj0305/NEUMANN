"""LOOP-3 runner on the structural suite (loop3_suite.py). Frozen loop2.py / loop3_dev.py are imported, not edited.

Conditions (between-cycle learning as in LOOP-2; one forward solver for all):
  F   first-order substrate only, no learning
  L   F + verified solutions become operators
  B   L + LOOP-2 bidirectional stage          R   L + LOOP-2-diag relational stage (terminal relations)
  FX  L + fix(g) for EVERY g of size <= K over the current vocabulary (brute force over the generic construct)
  D   L + deduction through fix: fix(g)(x) = y implies g(y) = y, so fix(g) is proposed for a task only when g fixes all
      of its training outputs and moves at least one input (lambda^2-style witness; an existing method -> baseline)
Every cycle's CPU includes learning, proposals, the bidirectional stage; the final judge is timed separately and
reported (lifecycle cost).
"""
import json, sys, time
import loop2, loop3_dev, loop3_suite as S
from loop2 import safe, verify, size

K = 3
FIX_STEPS = 64


def set_dom(dom):
    if dom == "list":
        loop2.set_domain("list")
        # LOOP-2's cap (48) is below the outputs of correct programs on the final range (inputs of length 20-30,
        # e.g. a palindrome has length 40-60); a cap below the judge's range makes the judge wrong
        loop2.DOM["big"] = lambda v: v is None or len(v) > 200
        loop2.UNARY = dict(loop2.UNARY)
        return
    spec = S.DOMAINS[dom]
    spec["name"] = dom
    if "universe" not in spec:
        spec["universe"] = S.UNIVERSE[dom]()
    loop2.DOM, loop2.UNARY, loop2.BINARY = spec, dict(spec["U"]), spec["B"]


def fix_eval(g, v, inv):
    for _ in range(FIX_STEPS):
        w = safe(g, v, inv)
        if w is None:
            return None
        if w == v:
            return v
        v = w
    return None


def small_programs(vocab_u, inv, probes, k=K):
    """all one-argument programs with <= k nodes over the current vocabulary, one per behaviour on the probes"""
    by_size = {0: ["x"]}
    seen = {tuple(safe("x", p, inv) for p in probes)}
    out = []
    for s in range(1, k + 1):
        cur = []
        for op in vocab_u:
            for p in by_size[s - 1]:
                cur.append((op[0], op[1], p) if isinstance(op, tuple) else (op, p))
        for op in loop2.BINARY:
            for s1 in range(0, s):
                for p in by_size[s1]:
                    for q in by_size[s - 1 - s1]:
                        cur.append((op, p, q))
        keep = []
        for p in cur:
            b = tuple(safe(p, x, inv) for x in probes)
            if all(v is None for v in b) or b in seen:
                continue
            seen.add(b); keep.append(p); out.append(p)
        by_size[s] = keep
    return out


def register_fix(g, inv, registry):
    key = repr(g)
    if key not in registry:
        name = f"fix[{key}]"
        loop2.UNARY[name] = (lambda gg: (lambda v: fix_eval(gg, v, inv)))(g)
        registry[key] = name
    return registry[key]


def run_suite(cond, dom, seed, which="dev", suite_commit=None, cycles=12, budget=30000, cap=960000, log=print):
    set_dom(dom)
    import random
    fams = S.families(dom, which, suite_commit)
    spec = loop2.DOM
    tasks = [S.make_task(spec, S.FAMILIES[dom][f], f"{seed}:{f}") for f in fams]
    rp = random.Random(f"{seed}:probe")
    probes = [spec["inp"]["probe"](rp) for _ in range(30)]
    inv, origin = [], []
    vocab = list(spec["U"])
    beh = {tuple(safe((op, "x"), p, inv) for p in probes) for op in spec["U"]} | {tuple(probes)}
    solved, hist = {}, []
    fixreg = {}
    rs = random.Random(f"{seed}:stress")
    sizes = {"rel": (8, 12), "nat": None, "list": None}
    stress = [spec["inp"]["valid"](rs) for _ in range(12)]     # unlabeled, from the valid size range (no answers)
    cyc_solved_prev = True
    invs = loop2.Inverses()
    if cond in ("B", "R"):
        loop2.bidir_stage = loop3_dev.bidir_stage_R if cond == "R" else _B_STAGE

    def add_op(prog, kind, **kw):
        b = tuple(safe(prog, p, inv) for p in probes)
        if b in beh or all(v is None for v in b):
            return None
        beh.add(b); inv.append(prog); origin.append(dict(kind=kind, **kw)); vocab.append(("I", len(inv) - 1))
        return len(inv) - 1

    for cyc in range(cycles):
        t0 = time.process_time()
        extra_all, extra_task = [], {}
        if cond == "FX":
            for g in small_programs(vocab, inv, probes):
                extra_all.append(register_fix(g, inv, fixreg))
        if cond in ("RI", "RIx"):
            # autonomous concept formation from the substrate's own dynamics (no task data): iterate every small step
            # g on fresh, larger, unlabeled inputs; keep fix(g) only if it (a) converges on all of them, (b) needs more
            # than two steps somewhere (genuinely iterative), (c) agrees with no step-free program of size <= K and with
            # no existing operator there (irreducible). Kept closures become operators (status OBSERVED).
            if cyc == 0 or cyc_solved_prev:
                firsto = small_programs(vocab, inv, stress)
                ref_beh = {tuple(safe(p, u, inv) for u in stress) for p in firsto} | \
                          {tuple(safe(("I", k, "x"), u, inv) for u in stress) for k in range(len(inv))}
                for g in firsto:
                    outs, steps_max = [], 0
                    for u in stress:
                        v, st = u, 0
                        for st in range(FIX_STEPS):
                            w = safe(g, v, inv)
                            if w is None or w == v:
                                break
                            v = w
                        if w is None or safe(g, v, inv) != v:   # a real fixed point, not the last step of the cap
                            outs = None; break
                        outs.append(v); steps_max = max(steps_max, st)
                    if outs is None or steps_max <= 2 or tuple(outs) in ref_beh:
                        continue
                    name = register_fix(g, inv, fixreg)
                    if cond == "RI":
                        k = add_op((name, "x"), "closure", step=repr(g), cycle=cyc)
                        if k is not None:
                            ref_beh.add(tuple(outs))
        if cond == "D":
            cands = small_programs(vocab, inv, probes)
            for i, t in enumerate(tasks):
                if i in solved:
                    continue
                props = []
                for g in cands:
                    if all(safe(g, y, inv) == y for _, y in t["train"]) and \
                            any(safe(g, x, inv) != x for x, _ in t["train"]):
                        props.append(register_fix(g, inv, fixreg))
                extra_task[i] = props
        cs = {op: 2 for op in vocab + list(loop2.BINARY) + extra_all + [n for v in extra_task.values() for n in v]}
        new, nodes_c, cyc_solved = [], 0, []
        for i, t in enumerate(tasks):
            if i in solved:
                continue
            voc = vocab + extra_all + extra_task.get(i, [])
            prog, nodes = loop2.solve(t, voc, inv, budget, cs)
            nodes_c += nodes
            if prog is not None:
                solved[i] = {"cycle": cyc, "via": "forward", "prog": prog}
                cyc_solved.append(i); new.append(prog)
        if cond in ("B", "R"):
            uns = [i for i in range(len(tasks)) if i not in solved]
            matches, _, nb = loop2.bidir_stage(tasks, uns, vocab, inv, invs, min(budget, loop2.POOL_CAP), cs)
            nodes_c += nb
            for i, full, c in matches:
                solved[i] = {"cycle": cyc, "via": "bidir", "prog": full}
                cyc_solved.append(i)
        if cond != "F":
            for i in cyc_solved:
                add_op(solved[i]["prog"], "solution", task=fams[i])
        cyc_solved_prev = bool(cyc_solved)
        cpu = time.process_time() - t0
        hist.append({"cycle": cyc, "solved_now": [fams[i] for i in cyc_solved], "nodes": nodes_c, "cpu": round(cpu, 2),
                     "vocab": len(vocab), "extra_all": len(extra_all),
                     "extra_task_mean": round(sum(map(len, extra_task.values())) / max(1, len(extra_task)), 1),
                     "budget": budget, "total": len(solved)})
        log(f"{cond} {dom} {seed} c{cyc}: +{len(cyc_solved)} {[fams[i] for i in cyc_solved]} total {len(solved)}/{len(tasks)}"
            f" nodes {nodes_c} cpu {cpu:.1f}s vocab {len(vocab)} fixall {len(extra_all)}")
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
        v["family"] = fams[i]
    judge_cpu = time.process_time() - t0
    return {"cond": cond, "domain": dom, "seed": seed, "which": which, "families": fams,
            "solved": {fams[i]: v for i, v in solved.items()}, "hist": hist,
            "cpu": round(sum(h["cpu"] for h in hist), 2), "judge_cpu": round(judge_cpu, 2),
            "nodes": sum(h["nodes"] for h in hist), "ops": [repr(p) for p in inv], "origin": origin,
            "maxrss_mb": round(__import__("resource").getrusage(__import__("resource").RUSAGE_SELF).ru_maxrss / 1024)}


_B_STAGE = loop2.bidir_stage

if __name__ == "__main__":
    cond, dom, seed, out = sys.argv[1:5]
    sc = open(__file__.replace("loop3.py", "results/LOOP3_SUITE_COMMIT.txt")).read().strip().split("=")[1]
    which = sys.argv[5] if len(sys.argv) > 5 else "dev"
    assert which == "dev" or len(sys.argv) > 6 and sys.argv[6] == "SEALED_OK", "eval families are sealed"
    res = run_suite(cond, dom, seed, which, sc, log=lambda s: print(s, flush=True))
    json.dump(res, open(out, "w"), default=str)
