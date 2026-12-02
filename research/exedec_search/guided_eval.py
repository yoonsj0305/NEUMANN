import sys, json, time
import numpy as np
sys.path.insert(0, ".")
from deepcoder_synth import synthesize, to_program, check, parse_inputs
from learn import feats
W = np.load("guide_W.npy"); TOK = json.load(open("guide_tokens.json"))
split = sys.argv[1]; stride = int(sys.argv[2]); budget = float(sys.argv[3])
rows = [json.loads(l) for l in open(f"/home/claude/ext/exedec/data/test_data/deepcoder/{split}.jsonl")][::stride]
solved, cpu, out = 0, 0.0, []
for d in rows:
    t = time.process_time()
    p = 1 / (1 + np.exp(-feats(d["inputs"], d["outputs"]) @ W))
    order = [TOK[i] for i in np.argsort(-p)]
    expr = None
    for K, frac in ((10, 0.25), (18, 0.30), (len(TOK), 1.0)):
        left = budget - (time.process_time() - t)
        if left <= 0: break
        expr, _ = synthesize(d["inputs"], d["outputs"], time_limit=min(left, budget * frac) if K < len(TOK) else left,
                             allowed=set(order[:K]))
        if expr is not None: break
    dt = time.process_time() - t; cpu += dt
    okk = False; prog = None
    if expr is not None:
        prog = to_program(expr, list(parse_inputs(d["inputs"][0]).keys())); okk = check(prog, d["inputs"], d["outputs"])
    solved += okk
    out.append({"index": d["index"], "solved": okk, "program": prog, "gold": d["program"], "cpu": round(dt, 3)})
print(json.dumps({"split": split, "guided": True, "n": len(rows), "solved": solved, "cpu_mean": round(cpu / len(rows), 3)}), flush=True)
json.dump(out, open(f"guided_{split}_{len(rows)}.json", "w"))
