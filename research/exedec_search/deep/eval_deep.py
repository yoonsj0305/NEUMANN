import sys, json, time, random
sys.path.insert(0, ".")
import fast
from fast import D, parse_inputs, to_program
tasks = json.load(open(sys.argv[1])); lo, hi = int(sys.argv[2]), int(sys.argv[3]); budget = float(sys.argv[4]); tag = sys.argv[5]
if len(sys.argv) > 6:
    fast.load_macros(json.load(open(sys.argv[6])))
def rand_like(v, r): return [r.randint(-10, 10) for _ in range(r.randint(0, 5))] if type(v) == list else r.randint(0, 5)
def strict(prog, d, seed):
    base = parse_inputs(d["inputs"][0]); r = random.Random(seed); g = D.Program.from_str(d["program"]); p = D.Program.from_str(prog); n = 0; tries = 0
    while n < 50 and tries < 2000:
        tries += 1
        env = {k: rand_like(v, r) for k, v in base.items()}; args = [env[f"x{j}"] for j in range(len(env))]
        gs = g.run(args)
        if gs is None: continue
        n += 1; ps = p.run(args)
        if ps is None or ps.get_output() != gs.get_output(): return False
    return True
fast.synthesize(tasks[0]["inputs"], tasks[0]["outputs"], time_limit=2)
out = []
for d in tasks[lo:hi]:
    t = time.process_time(); e = fast.synthesize(d["inputs"], d["outputs"], max_stmts=8, time_limit=budget); dt = time.process_time() - t
    prog = None; ok = st = False
    if e is not None:
        prog = to_program(e, list(parse_inputs(d["inputs"][0]).keys()))
        try:
            ok = fast.check(prog, d["inputs"], d["outputs"]); st = ok and strict(prog, d, d["index"])
        except Exception:
            ok = st = False
    out.append({"index": d["index"], "length": d["length"], "solved": ok, "strict": st, "program": prog, "cpu": round(dt, 2)})
    print(json.dumps(out[-1]), flush=True)
json.dump(out, open(f"{tag}_{lo}_{hi}.json", "w"))
