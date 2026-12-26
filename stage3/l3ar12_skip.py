"""AR12 P0-A amendment 1 (contract results/L3/L3_AR12_CONTRACT.md): learning whether to run the search families after the
exact fragments, on the paired table results/L3/ar12/A/runs2 (C11 = with search, X12 = exact fragments only).

Every policy decides, for each task that has a library, which order to use, using only the tasks before it (online,
harness stream order). Cost of a task = the worker CPU of the chosen run (+ feature CPU for feature policies); answer =
the chosen run's verdict. Usage: python3 l3ar12_policy.py"""
import json, math, os, random, time
import numpy as np
import loop2, loop3
import l3ar_harness as H, l3s7_axiom as S7, l3s5_axiom as X

RUNS = "results/L3/ar12/A/runs2"
SEARCH = lambda f: f is not None and f not in ("L2", "C1", "LC")
ORDER = ("eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2")
FAMS = ("E1", "E2", "R1", "R2", "TC", "S1", "S2")


def tasks_of(s):
    ts = H.family_tasks(s) if s in FAMS else H.public_tasks(s)
    return {t.name: t for t in ts}


def ev(p, x):
    try:
        return p(x)
    except Exception:
        return None


def features(task, lib):
    """structural features from the fit data and the library only (no search)"""
    loop3.set_dom(task.domain)
    fit = task._fit(); xs = [x for x, _ in fit]; ys = [y for _, y in fit]
    n = len(xs)
    U = list(loop2.UNARY.values())
    preds = [S7.predictor(sp) for sp in lib]           # (empty library: the library probes are 0)
    f2 = f3 = f4 = 0.0
    for p in preds:
        gx = [ev(p, x) for x in xs]
        f2 = max(f2, sum(a == y for a, y in zip(gx, ys)) / n)
        for u in U:
            inner = [ev(p, ev(u, x)) for x in xs]
            outer = [ev(u, a) if a is not None else None for a in gx]
            f3 = max(f3, sum(a == y for a, y in zip(inner, ys)) / n)
            f4 = max(f4, sum(a == y for a, y in zip(outer, ys)) / n)
    f5 = max([sum(ev(u, x) == y for x, y in zip(xs, ys)) / n for u in U] + [sum(x == y for x, y in zip(xs, ys)) / n])
    f6 = len(set(map(repr, ys))) / n
    dom = [task.domain == d for d in ("nat", "rel", "list")]
    return [math.log1p(len(lib)), f2, f3, f4, f5, f6] + [float(d) for d in dom]


def stream():
    out = []
    for s in ORDER:
        C = {r["name"]: r for r in json.load(open(f"{RUNS}/{s}_C11.json"))}
        F = {r["name"]: r for r in json.load(open(f"{RUNS}/{s}_X12.json"))}
        T = tasks_of(s)
        prev = {}                                       # library = the previous generation's solved laws (C11), per domain
        cur = {}
        gen = None
        for r in json.load(open(f"{RUNS}/{s}_C11.json")):
            if r["generation"] != gen:
                if gen is not None:
                    prev = cur
                cur = {}; gen = r["generation"]
            lib = list(prev.get(r["domain"], [])) if r["library_in"] else []
            c, f = C[r["name"]], F[r["name"]]
            t0 = time.process_time()
            feat = features(T[r["name"]], lib) + [float(f.get("spec") is not None),
                                                  float((f.get("evidence") or {}).get("candidates") or 0) > 1]
            fcpu = time.process_time() - t0
            out.append({"set": s, "name": r["name"], "domain": r["domain"], "has_lib": True, "feat": feat, "fcpu": fcpu,
                        "cost_base": c.get("worker_task_cpu") or 0.0, "cost_lc": f.get("worker_task_cpu") or 0.0,
                        "v_base": c["verdict"], "v_lc": f["verdict"], "lc_answer": SEARCH((c.get("spec") or {}).get("form")),
                        "rep": (c.get("spec") or {}).get("form")})
            if c.get("spec"):
                cur.setdefault(r["domain"], []).append(c["spec"])
    return out


def fit_lr(Xm, y, l2=1e-2, steps=300, lr=0.5):
    w = np.zeros(Xm.shape[1])
    for _ in range(steps):
        p = 1 / (1 + np.exp(-Xm @ w))
        w -= lr * (Xm.T @ (p - y) / len(y) + l2 * w)
    return lambda x: 1 / (1 + np.exp(-x @ w))


def fit_mlp(Xm, y, h=8, steps=400, lr=0.05, seed=0):
    rng = np.random.default_rng(seed)
    W1 = rng.normal(0, 0.5, (Xm.shape[1], h)); b1 = np.zeros(h); W2 = rng.normal(0, 0.5, h); b2 = 0.0
    for _ in range(steps):
        Z = np.tanh(Xm @ W1 + b1); p = 1 / (1 + np.exp(-(Z @ W2 + b2)))
        g = (p - y) / len(y)
        gW2 = Z.T @ g; gb2 = g.sum(); gZ = np.outer(g, W2) * (1 - Z ** 2)
        W1 -= lr * (Xm.T @ gZ + 1e-3 * W1); b1 -= lr * gZ.sum(0); W2 -= lr * (gW2 + 1e-3 * W2); b2 -= lr * gb2
    return lambda x: 1 / (1 + np.exp(-(np.tanh(x @ W1 + b1) @ W2 + b2)))


def run_policy(S, decide):
    cost, wrong, changed, lcfirst, lost = 0.0, 0, 0, 0, 0
    for i, t in enumerate(S):
        use_lc = t["has_lib"] and decide(i, t)
        if t["has_lib"] and decide.__name__ in ("lr", "mlp", "shuf"):
            cost += t["fcpu"]
        cost += t["cost_lc"] if use_lc else t["cost_base"]
        v = t["v_lc"] if use_lc else t["v_base"]
        wrong += v == "WRONG"
        changed += v != t["v_base"]
        lost += t["v_base"] == "VERIFIED" and v != "VERIFIED"
        lcfirst += use_lc
    return {"cost": round(cost, 2), "wrong": wrong, "verdict_changes_vs_base": changed, "skipped": lcfirst, "lost_certified": lost}


def main():
    S = stream()
    L = [i for i, t in enumerate(S) if t["has_lib"]]
    out = {"tasks": len(S), "search_answers": sum(t["lc_answer"] for t in S),
           "feature_cpu_total": round(sum(t["fcpu"] for t in S), 2)}
    res = {}

    def base(i, t): return False
    def fixed(i, t): return True
    res["BASE"] = run_policy(S, base); res["FIXED"] = run_policy(S, fixed)
    rc = []
    for sd in range(200):
        rr = random.Random(sd)
        def rnd(i, t, rr=rr): return rr.random() < 0.5
        rc.append(run_policy(S, rnd))
    res["RANDOM"] = {"cost": round(sum(r["cost"] for r in rc) / 200, 2), "wrong": round(sum(r["wrong"] for r in rc) / 200, 2),
                     "lost_certified": round(sum(r["lost_certified"] for r in rc) / 200, 2),
                     "verdict_changes_vs_base": round(sum(r["verdict_changes_vs_base"] for r in rc) / 200, 2)}

    def freq(i, t):
        past = [u for u in S[:i] if u["domain"] == t["domain"] and u["rep"]]
        return bool(past) and not any(SEARCH(u["rep"]) for u in past)
    res["FREQ"] = run_policy(S, freq)
    feats = {i: np.array([1.0] + S[i]["feat"]) for i in L}
    mu = None
    perm = list(L); random.Random(7).shuffle(perm)
    shuf_feat = {i: feats[j] for i, j in zip(L, perm)}

    def learner(kind, F):
        cache = {}
        def decide(i, t):
            past = [j for j in L if j < i]
            ys = np.array([float(S[j]["lc_answer"]) for j in past])
            if len(past) < 4 or ys.min() == ys.max():
                return False                               # no evidence yet: do not skip
            Xm = np.array([F[j] for j in past]); m = Xm[:, 1:].mean(0); sd = Xm[:, 1:].std(0) + 1e-6
            Z = np.hstack([Xm[:, :1], (Xm[:, 1:] - m) / sd]); x = np.hstack([F[i][:1], (F[i][1:] - m) / sd])
            model = fit_lr(Z, ys) if kind != "mlp" else fit_mlp(Z, ys)
            return float(model(x)) < 0.1
        decide.__name__ = kind
        return decide
    res["LR"] = run_policy(S, learner("lr", feats))
    res["MLP"] = run_policy(S, learner("mlp", feats))
    res["LR_shuffled"] = run_policy(S, learner("shuf", shuf_feat))
    orc = sum(t["cost_base"] if t["lc_answer"] or (t["v_base"] == "VERIFIED" and t["v_lc"] != "VERIFIED") else min(t["cost_base"], t["cost_lc"]) for t in S)
    res["ORACLE"] = {"cost": round(orc, 2)}
    by_set = {}
    for s in ORDER:
        idx = [t for t in S if t["set"] == s]
        by_set[s] = {"tasks": len(idx), "with_search": round(sum(t["cost_base"] for t in idx), 2),
                     "exact_only": round(sum(t["cost_lc"] for t in idx), 2), "search_answers": sum(t["lc_answer"] for t in idx)}
    out["policies"] = res; out["by_set"] = by_set
    os.makedirs("results/L3/ar12/A", exist_ok=True)
    json.dump(out, open("results/L3/ar12/A/policies_skip.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
