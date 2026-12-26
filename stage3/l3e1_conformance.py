"""EVAL1 prep C2: interface conformance on synthetic tasks written by Claude (NOT evaluation data).
Sends hand-made tasks through the worker protocol and checks statuses. Usage: python3 l3e1_conformance.py WORKER_DIR MODE"""
import json, random, subprocess, sys

WORKER, MODE = sys.argv[1], sys.argv[2]
r = random.Random(7)


def rel(n, p=0.4):
    return (n, sum(1 << (i * n + j) for i in range(n) for j in range(n) if r.random() < p))


def conv(x):
    n, m = x
    return (n, sum(1 << (j * n + i) for i in range(n) for j in range(n) if m >> (i * n + j) & 1))


def succ_set(x, p):
    n, m = x
    return [j for j in range(n) if m >> (p * n + j) & 1]


graphs = [rel(r.randint(2, 4)) for _ in range(24)]
tasks = {
    "sym_closure (rel->rel)": [(g, (g[0], g[1] | conv(g)[1])) for g in graphs[:8]],
    "pointer input -> relation": [([g, 0], g) for g in graphs[:8]],
    "relation -> single node": [(g, max(range(g[0]), key=lambda i: bin(g[1] >> (i * g[0]) & ((1 << g[0]) - 1)).count("1"))) for g in graphs[:8]],
    "pointer input -> node list": [([g, 0], succ_set(g, 0)) for g in graphs[:8]],
}
refs = {"t0": lambda x: (x[0], x[1] | conv(x)[1]) if isinstance(x, tuple) and len(x) == 2 and isinstance(x[0], int) else None}


def enc(v):
    return [enc(a) for a in v] if isinstance(v, (tuple, list)) else v


def dec(v):
    return tuple(dec(a) for a in v) if isinstance(v, list) else v


ids = {name: f"t{i}" for i, name in enumerate(tasks)}
req = {"kind": "law-session", "public": {"domain": "rel", "library": [], "query_cap": 64, "task_cpu": 24,
                                         "tasks": [{"id": ids[n], "fit": [[enc(x), enc(y)] for x, y in d]} for n, d in tasks.items()]}}
child = subprocess.Popen([sys.executable, "-B", "l3w_worker.py", MODE], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, cwd=WORKER)
child.stdin.write(json.dumps(req) + "\n"); child.stdin.flush()
asked, result = {}, None
while line := child.stdout.readline():
    msg = json.loads(line)
    if msg[0] == "result":
        result = msg[1]; break
    _, tid, x = msg
    asked[tid] = asked.get(tid, 0) + 1
    f = refs.get(tid)
    y = f(dec(x)) if f else None
    child.stdin.write(json.dumps(enc(y)) + "\n"); child.stdin.flush()
child.stdin.close(); rc = child.wait()
out = {"rc": rc, "defect": result is None, "asked": asked}
if result:
    out["records"] = {n: {"status": result["records"][ids[n]]["status"], "spec": result["records"][ids[n]]["spec"]} for n in tasks}
print(json.dumps(out, indent=1, default=str))
json.dump(out, open("results/L3/eval1prep/c2.json", "w"), indent=1, default=str)
