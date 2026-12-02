"""NEUMANN behaviour-deduplicated bottom-up synthesizer on the ExeDec DeepCoder DSL (no training).

A value is the tuple of its results on all I/O examples.  Expressions with the same behaviour are kept once
(the cheapest).  Search grows by statement count; the target is looked up by behaviour.  Programs are DAGs of
DSL statements; the found program is re-run with the official ExeDec interpreter to check it.
"""
import sys
import json
import time
import itertools

sys.path.insert(0, "/home/claude/ext/exedec")
from absl import flags
flags.FLAGS(["x"])
from tasks.deepcoder import deepcoder_dsl as D  # noqa: E402

MIN_I, MAX_I = -50, 50
LAM1_INT = [l for l in D.LAMBDAS if l.inputs_type == [int] and l.output_type == int]
LAM1_BOOL = [l for l in D.LAMBDAS if l.inputs_type == [int] and l.output_type == bool]
LAM2 = [l for l in D.LAMBDAS if l.inputs_type == [int, int]]
OPS = D.TOKEN_TO_OPERATION


def ok(v):
    if type(v) == int:
        return MIN_I <= v <= MAX_I
    if type(v) == list:
        return all(type(x) == int and MIN_I <= x <= MAX_I for x in v)
    return False


def parse_inputs(s):
    env = {}
    for part in s.split("|"):
        name, val = part.split("=")
        env[name.strip()] = D.str_to_result(val.strip())
    return env


def frz(vals):
    return tuple(tuple(v) if type(v) == list else v for v in vals)


def typ(vals):
    return list if type(vals[0]) == list else int


def apply_all(fn, args_vals):
    out = []
    for args in zip(*args_vals):
        try:
            r = fn(*args)
        except Exception:
            return None
        if r is None or not ok(r):
            return None
        out.append(r)
    return tuple(out)


def candidates(op, lam_sets, arg_types):
    """yield (token tuple, python fn of the value args)"""
    if op in ("Map",):
        for l in LAM1_INT:
            yield (op, l.token), (lambda f: lambda xs: [f(x) for x in xs])(l.func)
    elif op in ("Filter", "Count"):
        for l in LAM1_BOOL:
            if op == "Filter":
                yield (op, l.token), (lambda f: lambda xs: [x for x in xs if f(x)])(l.func)
            else:
                yield (op, l.token), (lambda f: lambda xs: len([x for x in xs if f(x)]))(l.func)
    elif op == "ZipWith":
        for l in LAM2:
            yield (op, l.token), (lambda f: lambda xs, ys: [f(x, y) for x, y in zip(xs, ys)])(l.func)
    elif op == "Scanl1":
        for l in LAM2:
            yield (op, l.token), (lambda f: lambda xs: D._scanl1(f, xs))(l.func)
    else:
        yield (op,), OPS[op].func


SIGS = {  # op -> value argument types
    "Head": [list], "Last": [list], "Minimum": [list], "Maximum": [list], "Reverse": [list], "Sort": [list],
    "Sum": [list], "Take": [int, list], "Drop": [int, list], "Access": [int, list],
    "Map": [list], "Filter": [list], "Count": [list], "ZipWith": [list, list], "Scanl1": [list],
}


def synthesize(inputs, outputs, max_stmts=5, time_limit=60.0, val_cap=3_000_000, allowed=None):
    envs = [parse_inputs(s) for s in inputs]
    target = tuple(D.str_to_result(o) for o in outputs)
    names = list(envs[0].keys())
    bank = {}          # frozen behaviour -> (cost, expr)
    vals = {}          # frozen behaviour -> actual per-example values
    by_cost = {0: []}
    target = frz(target)
    for n in names:
        raw = tuple(e[n] for e in envs)
        b = frz(raw)
        if b not in bank:
            bank[b] = (0, ("var", n))
            vals[b] = raw
            by_cost[0].append(b)
    if target in bank:
        return bank[target][1], 0
    t0 = time.process_time()
    for c in range(1, max_stmts + 1):
        by_cost[c] = []
        for op, sig in SIGS.items():
            for toks, fn in candidates(op, None, sig):
                if allowed is not None and " ".join(toks) not in allowed:
                    continue
                k = len(sig)
                # argument cost split: sum of arg costs == c - 1 (DAG sharing ignored -> upper bound)
                for costs in itertools.product(range(c), repeat=k):
                    if sum(costs) != c - 1:
                        continue
                    pools = []
                    for ty, cc in zip(sig, costs):
                        pools.append([b for b in by_cost[cc] if typ(vals[b]) == ty])
                    for args in itertools.product(*pools):
                        raw = apply_all(fn, [vals[a] for a in args])
                        if raw is None:
                            continue
                        r = frz(raw)
                        if r in bank:
                            continue
                        bank[r] = (c, ("app", toks, tuple(bank[a][1] for a in args)))
                        vals[r] = raw
                        by_cost[c].append(r)
                        if r == target:
                            return bank[r][1], c
                if time.process_time() - t0 > time_limit or len(bank) > val_cap:
                    return None, c
    return None, max_stmts


def to_program(expr, names):
    """linearise the expression DAG into an ExeDec DeepCoder program string"""
    lines = [f"{n} = INPUT" for n in names]
    memo = {}
    counter = [len(names)]

    def emit(e):
        if e[0] == "var":
            return e[1]
        key = repr(e)
        if key in memo:
            return memo[key]
        args = [emit(a) for a in e[2]]
        v = f"x{counter[0]}"
        counter[0] += 1
        lines.append(f"{v} = {' '.join(e[1])} {' '.join(args)}")
        memo[key] = v
        return v
    emit(expr)
    return " | ".join(lines)


def check(program, inputs, outputs):
    p = D.Program.from_str(program)
    for i, o in zip(inputs, outputs):
        env = parse_inputs(i)
        res = p.run([env[f"x{j}"] for j in range(len(env))])
        if res is None or D.result_to_str(res.get_output()) != o:
            return False
    return True


if __name__ == "__main__":
    split = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
    limit = float(sys.argv[3]) if len(sys.argv) > 3 else 60.0
    rows = [json.loads(l) for l in open(f"/home/claude/ext/exedec/data/test_data/deepcoder/{split}.jsonl")][::n]
    solved, cpu = 0, 0.0
    out = []
    for d in rows:
        t = time.process_time()
        expr, c = synthesize(d["inputs"], d["outputs"], time_limit=limit)
        dt = time.process_time() - t
        cpu += dt
        okk = False
        prog = None
        if expr is not None:
            names = list(parse_inputs(d["inputs"][0]).keys())
            prog = to_program(expr, names)
            okk = check(prog, d["inputs"], d["outputs"])
        solved += okk
        out.append({"index": d["index"], "solved": okk, "program": prog, "gold": d["program"], "cpu": round(dt, 3)})
    print(json.dumps({"split": split, "n": len(rows), "solved": solved, "rate": round(solved / len(rows), 4),
                      "cpu_total": round(cpu, 1), "cpu_mean": round(cpu / len(rows), 3)}), flush=True)
    json.dump(out, open(f"/home/claude/ext/nsynth/out_{split}_{len(rows)}.json", "w"))
