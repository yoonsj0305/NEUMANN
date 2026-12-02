"""Learned hypothesis choice from prediction error (no gold programs).
Train: 10-example tasks; the system sees 3, its candidates are graded on the other 7.
Features are generic program/behaviour properties; the chooser is logistic regression."""
import sys, json, time, random
import numpy as np
sys.path.insert(0, ".")
import fast
from fast import D, parse_inputs, to_program

def rand_inputs(base, r):
    return {k: ([r.randint(-10, 10) for _ in range(r.randint(0, 5))] if type(v) == list else r.randint(0, 5))
            for k, v in base.items()}

def count_ops(e, acc):
    if e[0] == "app":
        acc.append(e[1][0])
        for a in e[2]: count_ops(a, acc)
    return acc

def used_vars(e, acc):
    if e[0] == "var": acc.add(e[1])
    else:
        for a in e[2]: used_vars(a, acc)
    return acc

def features(cost, e, inputs, r):
    base = parse_inputs(inputs[0]); names = list(base.keys())
    prog = to_program(e, names)
    try:
        P = D.Program.from_str(prog)
    except Exception:
        return None, None
    defined, nonconst, outs = 0, 0, []
    for _ in range(30):
        env = rand_inputs(base, r); st = P.run([env[f"x{j}"] for j in range(len(env))])
        if st is not None:
            defined += 1; outs.append(repr(st.get_output()))
    ops = count_ops(e, [])
    f = [cost, len(ops), defined / 30, len(set(outs)) / 30, len(used_vars(e, set())) / len(names),
         sum(o in ("Access", "Take", "Drop") for o in ops), sum(o == "ZipWith" for o in ops),
         sum(o == "Map" for o in ops), sum(o in ("Filter", "Count") for o in ops), sum(o == "Scanl1" for o in ops),
         sum(o in ("Head", "Last", "Minimum", "Maximum", "Sum") for o in ops), 1.0]
    return np.array(f, dtype=float), P

def build(train, time_limit=10.0):
    X, Y, G = [], [], []
    r = random.Random(0)
    for ti, d in enumerate(train):
        ins, outs = d["inputs"][:3], d["outputs"][:3]
        cs = fast.synthesize_multi(ins, outs, time_limit=time_limit)
        for c, e in cs:
            f, P = features(c, e, ins, r)
            if f is None: continue
            ok = True
            for i, o in zip(d["inputs"][3:], d["outputs"][3:]):
                env = parse_inputs(i); st = P.run([env[f"x{j}"] for j in range(len(env))])
                if st is None or D.result_to_str(st.get_output()) != o: ok = False; break
            X.append(f); Y.append(1.0 if ok else 0.0); G.append(ti)
    return np.array(X), np.array(Y), np.array(G)

def fit(X, Y, l2=1e-2, iters=3000, lr=0.1):
    mu, sd = X[:, :-1].mean(0), X[:, :-1].std(0) + 1e-6
    Z = np.c_[(X[:, :-1] - mu) / sd, X[:, -1]]
    w = np.zeros(Z.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-Z @ w)); w -= lr * (Z.T @ (p - Y) / len(Z) + l2 * w)
    return {"w": w.tolist(), "mu": mu.tolist(), "sd": sd.tolist()}

def score(model, f):
    z = np.r_[(f[:-1] - np.array(model["mu"])) / np.array(model["sd"]), f[-1]]
    return float(z @ np.array(model["w"]))

if __name__ == "__main__":
    if sys.argv[1] == "train":
        train = json.load(open(sys.argv[2] if len(sys.argv) > 2 else "train_len_200_ex10.json"))
        t0 = time.process_time(); X, Y, G = build(train)
        m = fit(X, Y); json.dump(m, open("chooser.json", "w"))
        # how often is the cheapest candidate wrong while another is right (ambiguity rate)?
        amb = 0; fixable = 0; top_ok = 0; first_ok = 0
        for g in np.unique(G):
            idx = np.where(G == g)[0]
            first_ok += Y[idx[0]] > 0
            s = [score(m, X[i]) for i in idx]; top_ok += Y[idx[int(np.argmax(s))]] > 0
            if Y[idx].max() > 0: fixable += 1
        print(json.dumps({"tasks_with_candidates": int(len(np.unique(G))), "candidates": int(len(Y)), "positive": int(Y.sum()),
                          "any_correct": int(fixable), "cheapest_correct": int(first_ok), "learned_choice_correct": int(top_ok),
                          "cpu": round(time.process_time() - t0, 1), "w": [round(x, 2) for x in m["w"]]}))
    else:
        split, stride, budget = sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
        m = json.load(open("chooser.json")); r = random.Random(1)
        rows = [json.loads(l) for l in open(f"/home/claude/ext/exedec/data/test_data/deepcoder/{split}.jsonl")][::stride]
        out = []
        for d in rows:
            t = time.process_time(); cs = fast.synthesize_multi(d["inputs"], d["outputs"], time_limit=budget)
            best, bs, ncand = None, -1e9, len(cs)
            for c, e in cs:
                f, P = features(c, e, d["inputs"], r)
                if f is None: continue
                s = score(m, f)
                if s > bs: bs, best = s, e
            prog = to_program(best, list(parse_inputs(d["inputs"][0]).keys())) if best else None
            okk = False
            try: okk = prog is not None and fast.check(prog, d["inputs"], d["outputs"])
            except Exception: pass
            out.append({"index": d["index"], "solved": okk, "program": prog, "gold": d["program"], "cpu": round(time.process_time() - t, 3), "ncand": ncand})
        print(json.dumps({"split": split, "n": len(rows), "solved": sum(o["solved"] for o in out), "cpu_mean": round(np.mean([o["cpu"] for o in out]), 2)}))
        json.dump(out, open(f"chosen_{split}_{len(rows)}.json", "w"))
