"""Prototype driver (design chat, exploratory): one engine, no per-task changes.
 stage 1: top-level CEGIS enumeration (size <= 6) on fit examples
 stage 2: data-driven fold decomposition + CEGIS (body size <= 7)
 judged on fresh generator samples 11-20, 21-30, 31-40 (record: 41-100, 101-500)."""
import sys, time, json, random, resource
sys.path.insert(0, '.')
import fold_decomp as F
import ext1
from ext1 import *
import tasks as T

_orig = ext1.env_of_prompt
def envp(prompt, kind, k):
    env = _orig(prompt, kind, k)
    if k < 2:
        env = dict(env, X=(env["x"],))      # one-segment tasks: the whole input is segment X1
    return env
F.env_of_prompt = envp
ext1.env_of_prompt = envp

def judge(task, expr, lib, td, bins=((11, 20, 300), (21, 30, 300), (31, 40, 300), (41, 100, 100), (101, 500, 30))):
    out = {}
    for lo, hi, n in bins:
        r = random.Random("proto-judge:%s:%d" % (task, lo))
        ex = [T.draw(task, r, lo, hi) for _ in range(n)]
        envs = [envp(p, td.kind, max(td.k, 1)) for p, _, _ in ex]
        o = eval_expr(expr, envs, lib)
        out["%d-%d" % (lo, hi)] = round(sum(v is not None and list(v) == [a for a in y if a != "<eos>"]
                                           for v, (p, y, _) in zip(o, ex)) / n, 4)
    return out

def toplevel(td, lib, max_size=6):
    exs = []
    for p, y in td.fit_s:
        env = envp(p, td.kind, td.k)
        if len(y) > 0 and len(env["X"]) == max(td.k, 1):      # skip degenerate prompts without all segments
            exs.append((env, tuple(y)))
        if len(exs) >= 400:
            break
    st = {}
    body = F.enumerate_body_cegis(exs, lib, td.symbols, max(td.k, 1), max_size=max_size, stats=st)
    if body is None:
        return None, 0.0, st
    envs = [envp(p, td.kind, td.k) for p, _ in td.sel_s]
    return body, select_accuracy(td, eval_expr(body, envs, lib)), st

if __name__ == "__main__":
    voc = setup()
    names = list(TF0_MODULES) + list(EXT0_MODULES)
    lib = load_modules(voc, names)
    mod = json.loads((OUT / "checks" / "add2_module.json").read_text())
    lib["binary_addition"] = Module(mod, voc); LIB_CTX["binary_addition"] = lib["binary_addition"]
    tasks = sys.argv[1].split(",")
    for task in tasks:
        t0 = time.process_time()
        td = TaskData(task, voc)
        rec = {"task": task, "k": td.k}
        own = {"binary_addition": "binary_addition", "addition": "add"}.get(task)
        saved = lib.pop(own, None) if own else None          # never call the task's own module
        LIB_CTX.pop(own, None) if own else None
        expr, acc, st = toplevel(td, lib)
        rec["toplevel"] = {"found": show(expr) if expr else None, "select": acc, **st}
        if not (expr and acc >= 0.999):
            F.STATS.clear()
            expr, acc, _ = F.solve(task, lib, voc, max_size=7, log=lambda *a: None)
            rec["fold"] = {"found": show(expr) if expr else None, "select": acc}
        if expr and acc >= 0.999:
            rec["judge"] = judge(task, expr, lib, td)
        rec["cpu"] = round(time.process_time() - t0, 1)
        rec["maxrss_MB"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024
        if saved is not None:
            lib[own] = saved; LIB_CTX[own] = saved
        print(json.dumps(rec, ensure_ascii=False), flush=True)
