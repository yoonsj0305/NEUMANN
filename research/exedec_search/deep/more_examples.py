"""Give each deep task 10 examples: run its program on 7 more inputs drawn by the official input sampler."""
import sys, json, random
sys.path.insert(0, "/home/claude/ext")
from absl import flags
from exedec.tasks.deepcoder import deepcoder_dsl as dsl, old_sample_random
flags.FLAGS(["x"])
random.seed(5)
tasks = json.load(open("deep_test.json")); out = []
for d in tasks:
    P = dsl.Program.from_str(d["program"]); k = len(d["inputs"][0].split("|"))
    ins, outs = list(d["inputs"]), list(d["outputs"])
    tries = 0
    while len(ins) < 10 and tries < 5000:
        tries += 1
        x = old_sample_random.random_inputs(num_examples=1, num_inputs=k)[0]
        want = [type(dsl.str_to_result(p.split("=")[1].strip())) for p in d["inputs"][0].split("|")]
        if [type(v) for v in x] != want: continue
        try: st = P.run(x)
        except Exception: continue
        if st is None: continue
        ins.append(" | ".join(f"x{j} = {dsl.result_to_str(v)}" for j, v in enumerate(x))); outs.append(dsl.result_to_str(st.get_output()))
    if len(ins) == 10:
        out.append(dict(d, inputs=ins, outputs=outs))
json.dump(out, open("deep_test_ex10.json", "w")); print(len(out), "of", len(tasks))
