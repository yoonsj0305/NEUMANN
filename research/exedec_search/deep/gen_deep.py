"""Held-out deep tasks (length 6-8) with the official ExeDec sampler (full DSL, test distribution).
Also a learning curriculum of length 1-5 tasks (different seed); the learner only ever sees I/O."""
import sys, json, random
sys.path.insert(0, "/home/claude/ext")
from absl import flags
from exedec.tasks.deepcoder import deepcoder_dsl as dsl, old_sample_random, sample_random as S
from exedec.tasks import experiment as E
flags.FLAGS(["x"])
lengths = [int(x) for x in sys.argv[1].split(",")]; per = int(sys.argv[2]); seed = int(sys.argv[3]); tag = sys.argv[4]
random.seed(seed)
out = []
for L in lengths:
    got = 0
    while got < per:
        k = random.randint(1, 2); iv = []
        while len(iv) < k: iv.append(old_sample_random.random_new_variable(iv, ordered=True))
        ex_in = old_sample_random.random_inputs(num_examples=3, num_inputs=k)
        progs = {}
        S._get_programs_of_length(progs, length=L, is_train=False, canonical_variable_order=True, example_inputs=ex_in,
                                  input_variables=iv, experiment=E.Experiment.LENGTH_GENERALIZATION,
                                  early_stopping_probability=0.98)
        ps = list(progs.values())
        if not ps: continue
        ps = [p for p in ps if len(p.statements) == L]
        for p in random.sample(ps, min(5, len(ps), per - got)):
            outs = [p.run(i).get_output() for i in ex_in]
            ins = [" | ".join(f"{v} = {dsl.result_to_str(x)}" for v, x in zip(iv, i)) for i in ex_in]
            out.append({"index": len(out), "length": L, "inputs": ins, "outputs": [dsl.result_to_str(o) for o in outs],
                        "program": str(p)})
            got += 1
json.dump(out, open(f"{tag}.json", "w")); print(tag, len(out))
