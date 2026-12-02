"""Generate LENGTH_GENERALIZATION *train* tasks (programs length 1-4) with the official ExeDec sampler.
Only I/O is kept for learning; gold programs are stored separately and never read by the learner."""
import sys, json, random
sys.path.insert(0, "/home/claude/ext")
from absl import flags
from exedec.tasks.deepcoder import deepcoder_dsl as dsl, old_sample_random, sample_random
from exedec.tasks import experiment as E
flags.FLAGS(["x"])
random.seed(int(sys.argv[2]) if len(sys.argv) > 2 else 0)
n = int(sys.argv[1]); NEX = int(sys.argv[3]) if len(sys.argv) > 3 else 3
out = []
while len(out) < n:
    k = random.randint(1, 2)
    iv = []
    while len(iv) < k:
        iv.append(old_sample_random.random_new_variable(iv, ordered=True))
    ex_in = old_sample_random.random_inputs(num_examples=NEX, num_inputs=k)
    progs = sample_random.sample_programs_experiment(
        example_inputs=ex_in, input_variables=iv, experiment=E.Experiment.LENGTH_GENERALIZATION, is_train=True,
        canonical_variable_order=True, reject_dead_code=True, reject_redundant_code=True,
        reject_duplicate_output=True, reject_constant_output=True, num_programs=20)
    for p in progs:
        outs = [p.run(i).get_output() for i in ex_in]
        ins = [" | ".join(f"{v} = {dsl.result_to_str(x)}" for v, x in zip(iv, i)) for i in ex_in]
        out.append({"inputs": ins, "outputs": [dsl.result_to_str(o) for o in outs], "gold_hidden": str(p)})
json.dump(out[:n], open(f"train_len_{n}_ex{NEX}.json", "w"))
import collections
print(collections.Counter(len(str(d["gold_hidden"]).split("|")) for d in out[:n]))
