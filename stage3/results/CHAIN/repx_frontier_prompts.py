"""Prompts for a frontier-model comparison on the REPX tasks (run by a person; answers graded by grade()).
usage: python3 repx_frontier_prompts.py <seed text>  -> repx_frontier_<seed>.json (prompts + hidden answers)"""
import sys, json
seed = sys.argv[1]; sys.argv = ["x"]
sys.path.insert(0, ".")
import chain2 as C, indep
tasks, desc = (indep.make_fsm(seed[4:]) if seed.startswith("fsm:") else indep.make_rep(seed[4:]) if seed.startswith("rep:") else indep.make(seed))
C.TASKS.update(tasks)
out = []
for n in tasks:
    td = C.ChainTask(n, n_fit=200, n_sel=4)
    train = [(" ".join(p[1:-1]), " ".join(y)) for p, y in td.fit_s[:12]]
    tests = []
    lo, hi = tasks[n][3][0]
    import random
    r = random.Random("frontier:" + n)
    gen = tasks[n][0]
    for _ in range(5):
        p, y = gen(r, lo, hi)
        tests.append((" ".join(p[1:-1]), " ".join(y)))
    text = ("Each line maps an input token sequence to an output token sequence by one fixed rule. "
            "Infer the rule and give the output for each test input, one per line, tokens separated by spaces.\n\n"
            + "\n".join(f"{a} -> {b}" for a, b in train) + "\n\nTest inputs:\n" + "\n".join(t for t, _ in tests))
    out.append({"task": n, "prompt": text, "answers": [y for _, y in tests]})
json.dump(out, open(f"results/CHAIN/frontier_{seed.replace(':', '_')[:12]}_{seed.split(':')[-1]}.json", "w"), indent=1)
print(len(out), "prompts")
