"""AR53 standard synthesizer (contract results/L3/L3_AR53_CONTRACT.md): the comparison of equal expressivity.
Bottom-up enumeration of terms over x with the domain's base operations (the engine's L2 grammar, any size), with
observational equivalence (one term per value vector on the examples) and counterexample-guided refinement (CEGIS):
the smallest term consistent with the examples is checked by asking fresh points (low inputs first, then larger ones);
a disagreement becomes an example and the enumeration restarts. Same query cap (16) and CPU per task (24 s) as the
engine. STD+LIB: the same, with the laws the engine returned in earlier generations added as unary operations.
No learning: STD keeps nothing between tasks.
Usage: python3 l3std53.py <set> <STD|STDLIB> <outdir> [engine rows json for STDLIB]"""
import json, os, sys, time, random
import loop2, loop3
import l3s5_axiom as X, l3s7_axiom as S7, l3ar4_ss as SS

CPU, CAP, CHECKS = 24.0, 16, 3


def _ap1(op, v):
    try:
        w = op(v)
    except Exception:
        return None
    return None if w is None or loop2.DOM["big"](w) else w


def enumerate_first(ex, libops, t0):
    """smallest term (by size) whose values on ex equal the labels; None when the CPU budget ends"""
    xs = [x for x, _ in ex]
    ys = tuple(y for _, y in ex)
    U = [(k, v) for k, v in loop2.UNARY.items()] + [(f"lib{i}", f) for i, f in enumerate(libops)]
    B = list(loop2.BINARY.items())
    seen = {}
    lv = {1: {}}
    v0 = tuple(xs)
    lv[1][v0] = "x"; seen[v0] = "x"
    if v0 == ys:
        return "x"
    size = 1
    while True:
        size += 1
        cur = {}
        for v, t in lv[size - 1].items():
            for name, op in U:
                w = []
                for a in v:
                    b = _ap1(op, a)
                    if b is None:
                        w = None; break
                    w.append(b)
                if w is None:
                    continue
                w = tuple(w)
                if w not in seen and w not in cur:
                    cur[w] = (name, t)
                    if w == ys:
                        return cur[w]
            if time.process_time() - t0 > CPU:
                return None
        for a in range(1, size - 1):
            for v1, t1 in lv.get(a, {}).items():
                for v2, t2 in lv.get(size - 1 - a, {}).items():
                    for name, op in B:
                        w = []
                        for p, q in zip(v1, v2):
                            try:
                                b = op(p, q)
                            except Exception:
                                b = None
                            if b is None or loop2.DOM["big"](b):
                                w = None; break
                            w.append(b)
                        if w is None:
                            continue
                        w = tuple(w)
                        if w not in seen and w not in cur:
                            cur[w] = (name, t1, t2)
                            if w == ys:
                                return cur[w]
                    if time.process_time() - t0 > CPU:
                        return None
        if not cur:
            return None
        seen.update(cur); lv[size] = cur


def evaluate(t, x, libops):
    if t == "x":
        return x
    if len(t) == 2:
        a = evaluate(t[1], x, libops)
        if a is None:
            return None
        op = libops[int(t[0][3:])] if t[0].startswith("lib") else loop2.UNARY[t[0]]
        return _ap1(op, a)
    a, b = evaluate(t[1], x, libops), evaluate(t[2], x, libops)
    if a is None or b is None:
        return None
    try:
        w = loop2.BINARY[t[0]](a, b)
    except Exception:
        return None
    return None if w is None or loop2.DOM["big"](w) else w


def tsize(t):
    return 1 if isinstance(t, str) else 1 + sum(tsize(c) for c in t[1:])


def solve(task, libops):
    t0 = time.process_time()
    ex = [(x, y) for x, y in task._fit() if y is not None]
    oracle = task.meta.get("oracle") or task.function
    asked = set(x for x, _ in ex)
    pool = [x for x in list(range(0, 64)) + list(SS.larger("nat", [x for x, _ in ex], 32)) if x not in asked]
    q = 0
    while True:
        t = enumerate_first(ex, libops, t0)
        if t is None:
            return None, q, time.process_time() - t0, len(ex), asked
        ok, checked = True, 0
        while checked < CHECKS and pool and q < CAP:
            x = pool.pop(0); asked.add(x)
            y = oracle(x); q += 1
            if y is None:                              # (AR54: an unanswered query reveals nothing; the point stays judged)
                asked.discard(x)
                continue
            checked += 1
            if evaluate(t, x, libops) != y:
                ex.append((x, y)); ok = False; break
        if ok:
            return t, q, time.process_time() - t0, len(ex), asked
        if q >= CAP:                                   # no query left: answer with what the examples support
            t = enumerate_first(ex, libops, t0)
            return t, q, time.process_time() - t0, len(ex), asked


def judge(task, t, libops, asked):
    if t is None:
        return "UNSOLVED"
    for x in task._hidden(asked):
        if evaluate(t, x, libops) != task.function(x):
            return "WRONG"
    return "VERIFIED"


def main(which, arm, outdir, engine_rows=None):
    import l3ar_harness as H
    tasks = H.family_tasks(which) if hasattr(H, "family_tasks") else None
    import l3ar53_lineages as L53
    tasks = L53.tasks(H.T, which)
    loop3.set_dom("nat"); X.STREAMS = X.LISTS = None
    eng = {}
    if arm == "STDLIB" and engine_rows:
        for r in json.load(open(engine_rows)):
            if r.get("spec") and r.get("verdict") in ("VERIFIED", "WRONG", "PARTIAL", "UNSOLVED") is not None:
                eng.setdefault(r.get("generation", int(r["name"].split("-d")[-1]) if "-d" in r["name"] else 1), []).append(r["spec"])
    rows = []
    for t in tasks:
        loop3.set_dom("nat")
        libops = []
        if arm == "STDLIB":
            for g, specs in sorted(eng.items()):
                if g < t.generation:
                    for sp in specs:
                        try:
                            libops.append(S7.predictor(S7._norm(sp)))
                        except Exception:
                            pass
        term, q, cpu, nex, asked = solve(t, libops)
        v = judge(t, term, libops, asked)          # (AR54 correction: judged on every hidden point except fit and asked)
        rows.append({"name": t.name, "generation": t.generation, "arm": arm, "verdict": v, "worker_task_cpu": round(cpu, 3),
                     "queries": q, "examples": nex, "term": repr(term) if term else None, "size": tsize(term) if term else None,
                     "library_ops": len(libops)})
        print(which, arm, t.name, v, round(cpu, 2), q, flush=True)
    os.makedirs(outdir, exist_ok=True)
    json.dump(rows, open(os.path.join(outdir, f"{which}_{arm}.json"), "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
