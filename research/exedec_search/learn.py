"""Wake-sleep learning of search guidance from the system's own solutions (no gold programs).
wake: solve train-distribution tasks; sleep: fit P(token used | I/O features); test: guided search."""
import sys, json, time, math
import numpy as np
sys.path.insert(0, ".")
from deepcoder_synth import synthesize, to_program, check, parse_inputs, D, SIGS, candidates

TOKENS = sorted({" ".join(t) for op, sig in SIGS.items() for t, _ in candidates(op, None, sig)})

def feats(inputs, outputs):
    envs = [parse_inputs(s) for s in inputs]; outs = [D.str_to_result(o) for o in outputs]
    f = []
    ins = [v for e in envs for v in e.values()]
    lists_in = [v for v in ins if type(v) == list]
    f.append(float(all(type(o) == list for o in outs)))
    f.append(float(len(envs[0]) == 2))
    f.append(float(any(type(v) == int for v in envs[0].values())))
    for o, e in zip(outs, envs):
        pass
    def agg(fn):
        vals = [fn(o, e) for o, e in zip(outs, envs)]
        return float(np.mean([1.0 if v else 0.0 for v in vals]))
    L = lambda e: [v for v in e.values() if type(v) == list]
    f += [
        agg(lambda o, e: type(o) == list and any(len(o) == len(x) for x in L(e))),
        agg(lambda o, e: type(o) == list and any(len(o) < len(x) for x in L(e))),
        agg(lambda o, e: type(o) == list and o == sorted(o)),
        agg(lambda o, e: type(o) == list and o == sorted(o, reverse=True)),
        agg(lambda o, e: type(o) == list and any(set(o) <= set(x) for x in L(e))),
        agg(lambda o, e: type(o) == list and any(sorted(o) == sorted(x) for x in L(e))),
        agg(lambda o, e: type(o) == list and all(v >= 0 for v in o)),
        agg(lambda o, e: type(o) == list and all(v % 2 == 0 for v in o)),
        agg(lambda o, e: type(o) == list and len(o) > 1 and all(o[i] <= o[i+1] for i in range(len(o)-1))),
        agg(lambda o, e: type(o) == int and any(o in x for x in L(e))),
        agg(lambda o, e: type(o) == int and any(o == sum(x) for x in L(e))),
        agg(lambda o, e: type(o) == int and any(0 <= o <= len(x) for x in L(e))),
        agg(lambda o, e: type(o) == list and any(len(x) and o and o[0] == x[0] for x in L(e))),
        agg(lambda o, e: type(o) == list and any(len(x) and o and o[-1] == x[-1] for x in L(e))),
        agg(lambda o, e: type(o) == list and any(o == x[::-1] for x in L(e) if x)),
        agg(lambda o, e: type(o) == list and any(len(x) == len(o) and len(o) and all(a % 2 == 0 for a in o) for x in L(e))),
        agg(lambda o, e: type(o) == list and any(len(x) == len(o) and len(o) and all(abs(a) >= abs(b) for a, b in zip(o, x)) for x in L(e))),
        agg(lambda o, e: type(o) == list and any(len(x) == len(o) and len(o) and all(a <= b for a, b in zip(o, x)) for x in L(e))),
        agg(lambda o, e: type(o) == list and any(len(x) == len(o) and len(o) and all(a >= b for a, b in zip(o, x)) for x in L(e))),
        agg(lambda o, e: type(o) == list and len(o) > 0 and max(abs(v) for v in o) > 20),
    ]
    return np.array(f + [1.0])

def used_tokens(expr, acc):
    if expr[0] == "app":
        acc.add(" ".join(expr[1]))
        for a in expr[2]: used_tokens(a, acc)
    return acc

def fit(X, Y, l2=1e-2, iters=800, lr=0.5):
    W = np.zeros((X.shape[1], Y.shape[1]))
    for _ in range(iters):
        P = 1 / (1 + np.exp(-X @ W))
        W -= lr * (X.T @ (P - Y) / len(X) + l2 * W)
    return W

if __name__ == "__main__":
    train = json.load(open("train_len_600.json"))
    t0 = time.process_time(); X, Y, solved = [], [], 0
    for d in train:                                   # WAKE: solve own tasks, no gold
        expr, c = synthesize(d["inputs"], d["outputs"], max_stmts=4, time_limit=5.0)
        if expr is None: continue
        solved += 1
        X.append(feats(d["inputs"], d["outputs"]))
        u = used_tokens(expr, set()); Y.append([1.0 if t in u else 0.0 for t in TOKENS])
    wake = time.process_time() - t0
    X, Y = np.array(X), np.array(Y)
    W = fit(X, Y)                                     # SLEEP: learn guidance
    sleep = time.process_time() - t0 - wake
    np.save("guide_W.npy", W); json.dump(TOKENS, open("guide_tokens.json", "w"))
    print(json.dumps({"wake_solved": solved, "of": len(train), "wake_cpu": round(wake, 1), "sleep_cpu": round(sleep, 2),
                      "base_rate_top": sorted(zip(Y.mean(0).round(3), TOKENS))[-8:]}), flush=True)
