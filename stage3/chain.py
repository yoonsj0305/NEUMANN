"""Discovery chain (design chat, exploratory, 2026-12-02).

Three families, tasks whose short programs need programs the system itself discovered earlier.
Initial library: teacher-free modules only (TF-0 add/mul1/copy/reverse, binary_addition found by W from data).
Solver per task (unchanged across tasks): top-level CEGIS enumeration (size <= 6) then data-driven fold
decomposition (body <= 7).  Accepted programs (select >= 0.999) become library modules immediately ("expr" modules).
Fix-point passes over a shuffled task order until nothing new is solved.  Control: same, but nothing is admitted.
Judged on much longer inputs than were ever seen (exact match per example).
"""
import sys
import json
import time
import random
import argparse

sys.path.insert(0, ".")
import ext1
import fold_decomp as F
from ext1 import (setup, load_modules, Module, LIB_CTX, OUT, eval_expr, show, size, env_of_prompt, segments)

DIG = [str(i) for i in range(10)]


def lsb(n, base):
    s = []
    while True:
        s.append(str(n % base)); n //= base
        if n == 0:
            return s


def rnum(r, nd, base):
    if nd == 1:
        return r.randrange(base)
    return r.randrange(base ** (nd - 1), base ** nd)


# ------------------------------------------------------------------ tasks: (prompt tokens, answer tokens)
def t_mul(base):
    def g(r, lo, hi):
        a, b = rnum(r, r.randint(lo, hi), base), rnum(r, r.randint(lo, hi), base)
        return ["<bos>"] + lsb(a, base) + ["*"] + lsb(b, base) + ["="], lsb(a * b, base)
    return g


def t_mul3(base):
    def g(r, lo, hi):
        a, b, c = (rnum(r, r.randint(lo, hi), base) for _ in range(3))
        return (["<bos>"] + lsb(a, base) + ["*"] + lsb(b, base) + ["*"] + lsb(c, base) + ["="], lsb(a * b * c, base))
    return g


def t_sumsq(base):
    def g(r, lo, hi):
        a, b = rnum(r, r.randint(lo, hi), base), rnum(r, r.randint(lo, hi), base)
        return ["<bos>"] + lsb(a, base) + ["+"] + lsb(b, base) + ["="], lsb(a * a + b * b, base)
    return g


def t_pal(depth):
    def g(r, lo, hi):
        x = [str(r.randrange(10)) for _ in range(r.randint(lo, hi))]
        y = list(x)
        for _ in range(depth):
            y = y + y[::-1]
        return ["<bos>"] + x + ["="], y
    return g


TASKS = {
    "dec_mul": (t_mul(10), (1, 3), (4, 5), [(8, 12), (20, 30)]),
    "dec_mul3": (t_mul3(10), (1, 2), (3, 4), [(6, 10), (15, 25)]),
    "dec_sumsq": (t_sumsq(10), (1, 3), (4, 5), [(8, 12), (20, 30)]),
    "bin_mul": (t_mul(2), (1, 5), (7, 9), [(15, 25), (40, 80)]),
    "bin_mul3": (t_mul3(2), (1, 4), (6, 8), [(12, 20), (30, 60)]),
    "bin_sumsq": (t_sumsq(2), (1, 5), (7, 9), [(15, 25), (40, 80)]),
    "pal1": (t_pal(1), (1, 5), (6, 9), [(20, 40), (80, 120)]),
    "pal2": (t_pal(2), (1, 5), (6, 9), [(20, 40), (80, 120)]),
    "pal3": (t_pal(3), (1, 4), (5, 7), [(15, 30), (50, 80)]),
}
KIND = dict({d: "digit" for d in DIG}, **{"*": "op", "+": "op", "=": "=", "<bos>": "other"})


class ChainTask:
    """duck-types ext1.TaskData for fold_decomp"""
    def __init__(self, name, seed=0, n_fit=30000, n_sel=2000):
        gen, fit_r, sel_r, self.ood = TASKS[name]
        r = random.Random(f"{name}:{seed}")
        self.task, self.gen, self.kind = name, gen, KIND
        self.fit_s = [tuple(map(tuple, gen(r, *fit_r))) for _ in range(n_fit)]
        self.sel_s = [tuple(map(tuple, gen(r, *sel_r))) for _ in range(n_sel)]
        self.k = max(1, len(segments(self.fit_s[0][0][1:-1], KIND)))
        self.symbols = sorted({t for p, _ in self.fit_s[:2000] for t in p if KIND.get(t) == "digit"})
        self.fmt = ext1.module_format([list(p) for p, _ in self.fit_s[:2000]], KIND)


def envp(prompt, kind, k):
    env = env_of_prompt(prompt, kind, k)
    if k < 2:
        env = dict(env, X=(env["x"],))
    return env


F.env_of_prompt = envp
F.enumerate_body.__defaults__ = (8, 700_000, print)     # memory cap (7 GB machine)
ext1.env_of_prompt = envp


def select_acc(td, outs):
    return sum(o is not None and tuple(o) == tuple(y) for o, (_, y) in zip(outs, td.sel_s)) / len(td.sel_s)


def solve(td, lib, log):
    t0 = time.process_time()
    # stage 1: top-level CEGIS on fit examples
    exs = []
    for p, y in td.fit_s:
        env = envp(p, td.kind, td.k)
        if len(env["X"]) == td.k:
            exs.append((env, tuple(y)))
        if len(exs) >= 400:
            break
    st = {}
    body = F.enumerate_body_cegis(exs, lib, td.symbols, td.k, max_size=6, stats=st)
    if body is not None:
        acc = select_acc(td, eval_expr(body, [envp(p, td.kind, td.k) for p, _ in td.sel_s], lib))
        log(f"  top-level: {show(body)} select {acc:.4f} {st}")
        if acc >= 0.999:
            return body, acc, time.process_time() - t0, "top"
    # stage 2: data-driven fold decomposition (+ CEGIS)
    for ms in range(5, 9):
        for name, j, mode in F.list_sources(td.k):
            bex = F.body_examples(td, j, mode, max_ex=200)
            if len(bex) < 20:
                continue
            b = F.enumerate_body_cegis(bex, lib, td.symbols, td.k, max_size=ms, stats={})
            if b is None:
                continue
            envs = [envp(p, td.kind, td.k) for p, _ in td.sel_s]
            for init in [("const", c) for c in td.symbols] + [("X", i) for i in range(td.k)]:
                e = ("fold", b, init, F.list_expr(j, mode))
                acc = select_acc(td, eval_expr(e, envs, lib))
                if acc >= 0.999:
                    log(f"  fold: {show(e)} select {acc:.4f}")
                    return e, acc, time.process_time() - t0, "fold"
    return None, 0.0, time.process_time() - t0, None


def judge(td, expr, lib, n=200):
    out = {}
    r = random.Random(f"judge:{td.task}")
    for lo, hi in td.ood:
        ex = [td.gen(r, lo, hi) for _ in range(n)]
        o = eval_expr(expr, [envp(tuple(p), td.kind, td.k) for p, _ in ex], lib)
        out[f"{lo}-{hi}"] = sum(v is not None and list(v) == y for v, (_, y) in zip(o, ex)) / n
    return out


def expr_json(e):
    return json.loads(json.dumps(e))


def module_from(td, expr):
    return {"name": td.task, "kind": "expr", "format": td.fmt, "expr": expr_json(expr), "inputs": td.k}


def _calls(e):
    if isinstance(e, tuple):
        if e and e[0] == "call":
            yield e[1]
        for x in e[1:]:
            yield from _calls(x) if isinstance(x, tuple) else ()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--admit", type=int, default=1)
    ap.add_argument("--order", type=int, default=0)
    ap.add_argument("--tasks", default=",".join(TASKS))
    a = ap.parse_args()
    lines = []
    def log(s):
        print(s, flush=True); lines.append(s)
    voc = None
    t0 = time.process_time()
    # run with judging inline
    voc = setup()
    lib = load_modules(voc, ["add", "mul1", "copy", "reverse"])
    add2 = json.loads((OUT / "checks" / "add2_module.json").read_text())
    lib["binary_addition"] = Module(add2, voc); LIB_CTX["binary_addition"] = lib["binary_addition"]
    names = a.tasks.split(","); random.Random(a.order).shuffle(names)
    tds = {n: ChainTask(n) for n in names}
    exprs, solved, rounds = {}, {}, 0
    while True:
        rounds += 1; new = 0
        for n in names:
            if n in solved:
                continue
            log(f"[round {rounds}] {n} (library {len(lib)})")
            e, acc, cpu, how = solve(tds[n], lib, log)
            if e is None:
                log(f"  unsolved ({cpu:.1f}s)"); continue
            exprs[n] = e
            solved[n] = {"expr": show(e), "size": size(e), "select": acc, "cpu": round(cpu, 1), "round": rounds,
                         "how": how, "calls": sorted(set(_calls(e)))}
            new += 1
            if a.admit:
                m = Module(module_from(tds[n], e), voc); lib[n] = m; LIB_CTX[n] = m
            log(f"  SOLVED round {rounds} cpu {cpu:.1f}s calls {solved[n]['calls']}")
        if new == 0 or not a.admit:
            break
    for n in solved:
        solved[n]["judge"] = judge(tds[n], exprs[n], lib)
        log(f"judge {n}: {solved[n]['judge']}")
    res = {"admit": a.admit, "order": a.order, "order_names": names, "rounds": rounds, "solved": solved,
           "unsolved": [n for n in names if n not in solved], "cpu_total": round(time.process_time() - t0, 1)}
    tag = f"chain_admit{a.admit}_order{a.order}_n{len(names)}"
    json.dump(res, open(f"results/{tag}.json", "w"), indent=1)
    open(f"results/{tag}.log", "w").write("\n".join(lines))
    print(json.dumps({k: v for k, v in res.items() if k != "solved"}), flush=True)
