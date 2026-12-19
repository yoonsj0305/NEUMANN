"""External baseline: cvc5 SyGuS (programming by example), 2026-12-04.

Two encodings, tried in order, one 60 s CPU budget per task (child process):
  INT  inputs/outputs given as integers (LSB numerals parsed in the base read from the data; this is also the
       'use rep/parse directly' baseline): grammar  E -> x_i | 0 | 1 | E+E | E*E
  STR  digit strings: S -> x_i | S++S | rev(S) | from_int(I) ;  I -> to_int(S) | 0 | 1 | I+I | I*I
       (cvc5's str.to_int / str.from_int are decimal, most significant digit first)
A solution is accepted if it is exact on 48 training examples, then judged on the same OOD bins as NEUMANN.
usage: python3 cvc5_baseline.py <indep seed text> <out.json>
"""
import json, os, re, resource, subprocess, sys, time

ROOT = os.path.dirname(os.path.abspath(__file__))


def tok_base(tokens):
    d = [int(t) for t in tokens if t.isdigit()]
    return 2 if d and max(d) <= 1 else 10


def parse(seq, b):
    v = 0
    for i, t in enumerate(seq):
        v += int(t) * b ** i
    return v


def rep(v, b):
    if v == 0:
        return ["0"]
    out = []
    while v:
        out.append(str(v % b)); v //= b
    return out


def synth(enc, k, exs, tlimit_ms):
    import cvc5
    from cvc5 import Kind
    s = cvc5.Solver()
    s.setOption("sygus", "true")
    s.setOption("tlimit", str(tlimit_ms))
    s.setLogic("ALL")
    I, S = s.getIntegerSort(), s.getStringSort()
    if enc == "INT":
        xs = [s.mkVar(I, f"x{i}") for i in range(k)]
        st = s.mkVar(I, "E")
        g = s.mkGrammar(xs, [st])
        g.addRules(st, xs + [s.mkInteger(0), s.mkInteger(1), s.mkTerm(Kind.ADD, st, st), s.mkTerm(Kind.MULT, st, st)])
        f = s.synthFun("f", xs, I, g)
        for xv, yv in exs:
            s.addSygusConstraint(s.mkTerm(Kind.EQUAL, s.mkTerm(Kind.APPLY_UF, f, *[s.mkInteger(str(v)) for v in xv]),
                                          s.mkInteger(str(yv))))
    else:
        xs = [s.mkVar(S, f"x{i}") for i in range(k)]
        st, it = s.mkVar(S, "S"), s.mkVar(I, "I")
        g = s.mkGrammar(xs, [st, it])
        g.addRules(st, xs + [s.mkTerm(Kind.STRING_CONCAT, st, st), s.mkTerm(Kind.STRING_REV, st),
                             s.mkTerm(Kind.STRING_FROM_INT, it)])
        g.addRules(it, [s.mkTerm(Kind.STRING_TO_INT, st), s.mkInteger(0), s.mkInteger(1),
                        s.mkTerm(Kind.ADD, it, it), s.mkTerm(Kind.MULT, it, it)])
        f = s.synthFun("f", xs, S, g)
        for xv, yv in exs:
            s.addSygusConstraint(s.mkTerm(Kind.EQUAL, s.mkTerm(Kind.APPLY_UF, f, *[s.mkString(v) for v in xv]),
                                          s.mkString(yv)))
    r = s.checkSynth()
    if not r.hasSolution():
        return None
    return str(s.getSynthSolution(f))


# ---- tiny evaluator for the returned (define-fun / lambda) terms
def _tokens(t):
    return re.findall(r'\(|\)|"[^"]*"|[^\s()]+', t)


def _parse_sexp(toks):
    tk = toks.pop(0)
    if tk == "(":
        out = []
        while toks[0] != ")":
            out.append(_parse_sexp(toks))
        toks.pop(0)
        return out
    return tk


def make_fn(sol):
    sx = _parse_sexp(_tokens(sol))
    # forms: (lambda ((x0 Int) ...) body)
    if isinstance(sx, list) and sx and sx[0] == "lambda":
        params = [p[0] for p in sx[1]]; body = sx[2]
    else:
        raise ValueError(sol)

    def ev(e, env):
        if isinstance(e, str):
            if e in env:
                return env[e]
            if e.startswith('"'):
                return e[1:-1]
            if re.fullmatch(r"-?\d+", e):
                return int(e)
            raise ValueError(e)
        op, args = e[0], [ev(a, env) for a in e[1:]]
        if op == "+":
            return sum(args)
        if op == "*":
            r_ = 1
            for a in args:
                r_ *= a
            return r_
        if op == "str.++":
            return "".join(args)
        if op == "str.rev":
            return args[0][::-1]
        if op == "str.to_int":
            return int(args[0]) if args[0] and args[0].isdigit() else -1
        if op == "str.from_int":
            return str(args[0]) if args[0] >= 0 else ""
        raise ValueError(op)
    return lambda *v: ev(body, dict(zip(params, v)))


def one_task(spec):
    """child process: returns json result"""
    sys.path.insert(0, ROOT)
    os.chdir(ROOT)
    sys.argv = ["x"]
    import chain2 as C, indep
    seed, name = spec["seed"], spec["task"]
    tasks, desc = (indep.make_rep(seed[4:]) if seed.startswith("rep:") else indep.make_fsm(seed[4:]) if seed.startswith("fsm:") else indep.make(seed))
    C.TASKS.update(tasks)
    td = C.ChainTask(name, n_fit=600, n_sel=10)
    rows = []
    for p, y in td.fit_s:
        env = C.envp(p, td.kind, td.k)
        segs = list(env["X"]) if td.k > 1 else [env["x"]]
        if len(segs) == td.k:
            rows.append((segs, list(y)))
    t0 = time.process_time()
    b_in = tok_base([t for sg, _ in rows for s_ in sg for t in s_]); b_out = tok_base([t for _, y in rows for t in y])
    res = {"task": name, "desc": desc[name], "solution": None, "enc": None}
    for enc in ([spec["enc"]] if spec.get("enc") else ("INT", "STR")):
        t0 = time.process_time()
        left = 60.0
        if enc == "INT":
            data = [([parse(s_, b_in) for s_ in sg], parse(y, b_out)) for sg, y in rows]
            conv_in = lambda sg: [parse(s_, b_in) for s_ in sg]; conv_out = lambda v: rep(v, b_out)
        else:
            data = [(["".join(s_) for s_ in sg], "".join(y)) for sg, y in rows]
            conv_in = lambda sg: ["".join(s_) for s_ in sg]; conv_out = lambda v: list(v)
        try:
            sol = synth(enc, td.k, data[:20], int(left * 1000))
        except Exception as ex:   # noqa: BLE001
            sol = None; res["error_" + enc] = repr(ex)[:200]
        if sol is None:
            continue
        try:
            fn = make_fn(sol)
            ok = all(conv_out(fn(*conv_in(sg))) == y for sg, y in rows[:48])
        except Exception as ex:   # noqa: BLE001
            ok = False; res["eval_error"] = repr(ex)[:200]
        if ok:
            res.update(solution=sol, enc=enc)
            break
    res["cpu"] = round(time.process_time() - t0, 3)
    if res["solution"]:
        fn = make_fn(res["solution"])
        enc = res["enc"]
        judge = {}
        gen = tasks[name][0]
        import random
        for lo, hi in tasks[name][3]:
            r = random.Random(f"judge:{name}:{lo}")
            good = 0
            for _ in range(200):
                p, y = gen(r, lo, hi)
                env = C.envp(p, td.kind, td.k)
                sg = list(env["X"]) if td.k > 1 else [env["x"]]
                try:
                    if enc == "INT":
                        out = rep(fn(*[parse(s_, b_in) for s_ in sg]), b_out)
                    else:
                        out = list(fn(*["".join(s_) for s_ in sg]))
                except Exception:
                    out = None
                good += out == list(y)
            judge[f"{lo}-{hi}"] = good / 200
        res["judge"] = judge
    return res


if __name__ == "__main__":
    if sys.argv[1] == "--one":
        print(json.dumps(one_task(json.loads(sys.argv[2]))))
        sys.exit(0)
    seed, out = sys.argv[1], sys.argv[2]
    sys.path.insert(0, ROOT)
    import indep
    sys.argv = ["x"]
    names = list((indep.make_rep(seed[4:]) if seed.startswith("rep:") else indep.make_fsm(seed[4:]) if seed.startswith("fsm:") else indep.make(seed))[0])
    results = []
    for n in names:
        before = resource.getrusage(resource.RUSAGE_CHILDREN)
        # parallel portfolio (generous to cvc5): each encoding in its own process with its own 60 s budget;
        # solved if either solves; its cost is the cheaper successful encoding (CPU of that process)
        per = {}
        for enc in ("INT", "STR"):
            # sequential portfolio; an encoding is accepted only by validation on TRAINING data (48 examples, inside
            # the child). Out-of-distribution judging never influences which encoding runs or is chosen. (fix 2026-12-04)
            if enc == "STR" and per.get("INT", {}).get("solution"):
                continue
            b0 = resource.getrusage(resource.RUSAGE_CHILDREN)
            try:
                p = subprocess.run([sys.executable, os.path.abspath(__file__), "--one",
                                    json.dumps({"seed": seed, "task": n, "enc": enc})], capture_output=True, text=True, timeout=75)
                line = [l for l in p.stdout.splitlines() if l.startswith("{")]
                rr = json.loads(line[-1]) if line else {"task": n, "solution": None, "error": p.stderr[-300:]}
            except subprocess.TimeoutExpired:
                rr = {"task": n, "solution": None, "error": "timeout(75s)"}
            b1 = resource.getrusage(resource.RUSAGE_CHILDREN)
            rr["proc_cpu"] = round((b1.ru_utime + b1.ru_stime) - (b0.ru_utime + b0.ru_stime), 2)
            per[enc] = rr
        acc_ = [per[e_] for e_ in ("INT", "STR") if e_ in per and per[e_].get("solution")]
        pick = acc_[0] if acc_ else None                      # first training-validated encoding, in portfolio order
        r = dict(pick) if pick else {"task": n, "solution": None}
        r["per_encoding"] = {k_: {"solved": bool(v.get("solution")), "proc_cpu": v["proc_cpu"], "solver_cpu": v.get("cpu", 60.0),
                                  "judge": v.get("judge")} for k_, v in per.items()}
        r["proc_cpu"] = round(sum(v["proc_cpu"] for v in per.values()), 2)                 # everything that ran
        r["cpu"] = round(sum((v.get("cpu") if v.get("cpu") is not None else 60.0) for v in per.values()), 3)
        results.append(r)
        print(n, r.get("enc"), r.get("cpu"), r.get("proc_cpu"), (r.get("solution") or "")[:80], r.get("judge"), flush=True)
    ok = [r for r in results if r.get("judge") and min(r["judge"].values()) >= 0.99]
    summary = {"seed": seed, "solved_ok": len(ok), "accounting": "all encodings run, summed (fixed 2026-12-04)",
               "task_cpu_sum": round(sum(r.get("cpu") or 60 for r in results), 2),
               "proc_cpu_sum": round(sum(r["proc_cpu"] for r in results), 2), "results": results}
    json.dump(summary, open(out, "w"), indent=1)
    print("solved_ok", len(ok), "task_cpu_sum", summary["task_cpu_sum"], "proc_cpu_sum", summary["proc_cpu_sum"])
