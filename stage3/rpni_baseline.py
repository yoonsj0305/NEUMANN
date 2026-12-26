"""Domain-standard baseline for hidden-state tasks: AALpy RPNI (passive Mealy-machine learning), 2026-12-04.
  raw        RPNI on the training data as given (prefix-closed Mealy data built from the pairs)
  portfolio  an expert's portfolio: RPNI on the four views (input reversed or not) x (output reversed or not),
             first view that passes a 20% held-out check is used
Same training data (3000 examples, lengths 1-8), same OOD bins as NEUMANN; CPU per task measured in-process.
usage: python3 rpni_baseline.py <fsm seed text> <out.json>
"""
import json, random, sys, time, warnings
warnings.filterwarnings("ignore")
sys.argv, seed, out = ["x"], sys.argv[1], sys.argv[2]
sys.path.insert(0, ".")
import indep
from aalpy.learning_algs import run_RPNI

tasks, desc = indep.make_fsm(seed)


def learn(pairs):
    data, seen = [], {}
    for x, y in pairs:
        for i in range(1, len(x) + 1):
            k = tuple(x[:i])
            if k in seen and seen[k] != y[i - 1]:
                return None                         # not a left-to-right Mealy function on this view
            seen[k] = y[i - 1]
    data = [[list(k), v] for k, v in seen.items()]
    try:
        m = run_RPNI(data, automaton_type="mealy", print_info=False)
    except Exception:
        return None
    return m


def run(m, x):
    try:
        m.reset_to_initial()
        return tuple(m.step(a) for a in x)
    except Exception:
        return None


res = []
for name, (gen, fit, sel, ood) in tasks.items():
    r = random.Random(f"{name}:0")
    pairs = []
    for _ in range(3000):
        p, y = gen(r, *fit)
        pairs.append((tuple(p[1:-1]), tuple(y)))
    row = {"task": name, "desc": desc[name]}
    for mode in ("raw", "portfolio", "portfolio+decomp"):
        t0 = time.process_time()
        views = [(False, False)] if mode == "raw" else [(False, False), (False, True), (True, False), (True, True)]
        got = None
        # same goal decomposition as NEUMANN (fair comparison, 2026-12-04): y = A.B or B.A with A in {x, reverse(x)}
        decomps = [(None, None)]
        if mode == "portfolio+decomp":
            decomps += [(kn, side) for kn in ("x", "rx") for side in ("prefix", "suffix")]
        cand_sets = []
        for kn, side in decomps:
            if kn is None:
                cand_sets.append((None, None, pairs)); continue
            sub = []
            for x, y in pairs:
                a_ = x if kn == "x" else x[::-1]
                if side == "prefix" and y[:len(a_)] == a_:
                    sub.append((x, y[len(a_):]))
                elif side == "suffix" and len(y) >= len(a_) and y[len(y) - len(a_):] == a_:
                    sub.append((x, y[:len(y) - len(a_)]))
                else:
                    sub = None; break
            if sub:
                cand_sets.append((kn, side, sub))
        for kn, side, base_pairs in cand_sets:
          if got:
            break
          for ir, orv in views:
            vp = [((x[::-1] if ir else x), (y[::-1] if orv else y)) for x, y in base_pairs]
            cut = int(0.8 * len(vp))
            m = learn(vp[:cut])
            if m is None or not all(run(m, x) == y for x, y in vp[cut:cut + 300]):
                continue
            m = learn(vp)
            if m is not None:
                got = (m, ir, orv, kn, side)
                break
        cpu = time.process_time() - t0
        judge = None
        if got:
            m, ir, orv, kn, side = got
            judge = {}
            for lo, hi in ood:
                rr = random.Random(f"judge:{name}:{lo}")
                good = 0
                for _ in range(200):
                    p, y = gen(rr, lo, hi)
                    x = tuple(p[1:-1])
                    o = run(m, x[::-1] if ir else x)
                    if o is not None and orv:
                        o = o[::-1]
                    if o is not None and kn:
                        a_ = x if kn == "x" else x[::-1]
                        o = a_ + o if side == "prefix" else o + a_
                    good += o == tuple(y)
                judge[f"{lo}-{hi}"] = good / 200
        row[mode] = {"solved": bool(judge and min(judge.values()) >= 0.99), "judge": judge, "cpu": round(cpu, 3),
                     "states": got[0].size if got else None}
    res.append(row)
    print(name, desc[name], "| raw", row["raw"]["solved"], row["raw"]["cpu"], "| portfolio", row["portfolio"]["solved"],
          row["portfolio"]["cpu"], "| +decomp", row["portfolio+decomp"]["solved"], row["portfolio+decomp"]["cpu"], flush=True)
summ = {m: {"solved": sum(r[m]["solved"] for r in res), "cpu": round(sum(r[m]["cpu"] for r in res), 2)} for m in ("raw", "portfolio", "portfolio+decomp")}
json.dump({"seed": seed, "summary": summ, "results": res}, open(out, "w"), indent=1)
print(summ)
