"""WAKE: solve 10-example train-distribution tasks with the unchanged search (no gold read).
SLEEP: token prior from own solutions, -log p with add-one smoothing."""
import json, math, time, collections, sys
sys.path.insert(0, ".")
import bidir
from learn import used_tokens, TOKENS
train = json.load(open("train_len_200_ex10.json"))
cnt = collections.Counter(); solved = 0; t0 = time.process_time()
for d in train:
    e = bidir.synthesize(d["inputs"], d["outputs"], max_stmts=4, time_limit=5.0)
    if e is None: continue
    solved += 1
    for t in used_tokens(e, set()): cnt[t] += 1
tot = sum(cnt.values()); V = len(TOKENS)
prior = {t: -math.log((cnt[t] + 1) / (tot + V)) for t in TOKENS}
prior["<unk>"] = -math.log(1 / (tot + V))
json.dump(prior, open("prior_tokens.json", "w"))
print(json.dumps({"wake_solved": solved, "of": len(train), "cpu": round(time.process_time() - t0, 1),
                  "most_common": cnt.most_common(8), "rarest_cost": round(max(prior.values()), 2)}))
