"""AR13 P0-A (contract results/L3/L3_AR13_CONTRACT.md): evidence from a bounded probe for adaptive search, on the paired
traced runs results/L3/ar13/A/runs (T13 = full search with trace, X13 = exact fragments only with trace).
Probe = exact fragments + the first search pass's stage1 levels <= 1 + the L2 size <= 2 coverage probe.
Usage: python3 l3ar13_evidence.py"""
import json, os, random
import numpy as np
import l3ar12_policy as A12

RUNS = "results/L3/ar13/A/runs"
SEARCH = lambda f: f is not None and f not in ("L2", "C1", "LC")


def fam_of(form, spec):
    if form in ("L3", "L4r"):
        return f"{form}[{spec.get('h')}]"
    return form


def probe(tr):
    """entries of the first pass with level <= 1 (C2 and K excluded)"""
    out, passes = [], 0
    for e in tr or []:
        if e[0] == "PASS":
            passes += 1
            if passes > 1:
                break
            continue
        if e[0] in ("C2", "K"):
            continue
        if e[1] <= 1:
            out.append(e)
    return out


def stream():
    S = []
    for s in A12.ORDER:
        T = {r["name"]: r for r in json.load(open(f"{RUNS}/{s}_T13.json"))}
        Xr = {r["name"]: r for r in json.load(open(f"{RUNS}/{s}_X13.json"))}
        tasks = A12.tasks_of(s)
        prev, cur, gen = {}, {}, None
        for r in json.load(open(f"{RUNS}/{s}_T13.json")):
            if r["generation"] != gen:
                if gen is not None:
                    prev = cur
                cur = {}; gen = r["generation"]
            lib = list(prev.get(r["domain"], [])) if r["library_in"] else []
            t, x = T[r["name"]], Xr[r["name"]]
            ev = t.get("evidence") or {}
            pr = probe(ev.get("trace"))
            pcpu = sum(e[3] for e in pr) + ((ev.get("coverage2") or [0, 0])[1])
            spec = t.get("spec") or {}
            form = spec.get("form")
            ansfam = fam_of(form, spec) if SEARCH(form) else None
            in_probe = ansfam is not None and any(e[0] == ansfam and e[2] for e in pr)
            cov = (ev.get("coverage2") or [0, 0])[0]
            xe = x.get("evidence") or {}
            evid = [float(x.get("spec") is not None), float(xe.get("candidates") or 0), cov,
                    float(sum(1 for e in pr if e[2])), float(sum(1 for e in pr if not e[2] and e[4])), float(len(pr)), pcpu]
            import time
            t0 = time.process_time()
            stat = A12.features(tasks[r["name"]], lib)
            scpu = time.process_time() - t0
            S.append({"set": s, "name": r["name"], "domain": r["domain"], "evid": evid, "stat": stat, "fcpu": scpu, "pcpu": pcpu,
                      "cost_full": t.get("worker_task_cpu") or 0.0, "cost_exact": x.get("worker_task_cpu") or 0.0,
                      "v_full": t["verdict"], "v_stop": t["verdict"] if (ansfam is None and x["verdict"] == t["verdict"]) or in_probe else x["verdict"],
                      "label": float(SEARCH(form) and not in_probe), "rep": form})
            if t.get("spec"):
                cur.setdefault(r["domain"], []).append(t["spec"])
    return S


def lr_prob(F, i, S, kind):
    past = list(range(i))
    ys = np.array([S[j]["label"] for j in past])
    if len(past) < 4 or ys.min() == ys.max():
        return None
    Xm = np.array([F[j] for j in past]); m = Xm.mean(0); sd = Xm.std(0) + 1e-6
    Z = np.hstack([np.ones((len(past), 1)), (Xm - m) / sd]); x = np.hstack([[1.0], (np.array(F[i]) - m) / sd])
    model = A12.fit_lr(Z, ys) if kind != "mlp" else A12.fit_mlp(Z, ys)
    return float(model(x))


def auc(scores, labels):
    pos = [s for s, l in zip(scores, labels) if l]; neg = [s for s, l in zip(scores, labels) if not l]
    if not pos or not neg:
        return None
    return round(sum((p > n) + 0.5 * (p == n) for p in pos for n in neg) / (len(pos) * len(neg)), 3)


def evaluate(S, decide, feature_cost=True):
    cost = lost = wrong = stops = 0
    for i, t in enumerate(S):
        stop = decide(i, t)
        c = (t["cost_exact"] + t["pcpu"]) if stop else t["cost_full"]
        if feature_cost:
            c += t["fcpu"] if decide.__name__.startswith("static") else 0.0
        cost += c
        v = t["v_stop"] if stop else t["v_full"]
        lost += t["v_full"] == "VERIFIED" and v != "VERIFIED"
        wrong += v == "WRONG"; stops += stop
    return {"cost": round(cost, 2), "lost_certified": lost, "wrong": wrong, "stopped": stops}


def main():
    S = stream()
    out = {"tasks": len(S), "labels_search_beyond_probe": int(sum(t["label"] for t in S)),
           "probe_cpu_total": round(sum(t["pcpu"] for t in S), 2)}
    E = {i: t["evid"] for i, t in enumerate(S)}
    Sf = {i: t["stat"] + [0.0] * 0 for i, t in enumerate(S)}
    perm = list(range(len(S))); random.Random(7).shuffle(perm)
    Esh = {i: S[j]["evid"] for i, j in enumerate(perm)}
    probs = {}
    for name, F, kind in (("EVID", E, "lr"), ("EVID-MLP", E, "mlp"), ("STATIC", Sf, "lr"), ("EVID-shuffled", Esh, "lr")):
        probs[name] = [lr_prob(F, i, S, kind) for i in range(len(S))]
    res = {}

    def base(i, t): return False
    def fixed(i, t): return True
    res["BASE"] = evaluate(S, base); res["FIXED"] = evaluate(S, fixed)
    rr = [evaluate(S, (lambda r: (lambda i, t: r.random() < 0.5))(random.Random(sd))) for sd in range(200)]
    res["RANDOM"] = {k: round(sum(x[k] for x in rr) / 200, 2) for k in ("cost", "lost_certified", "wrong", "stopped")}
    for name in probs:
        P = probs[name]
        def dec(i, t, P=P): return P[i] is not None and P[i] < 0.1
        dec.__name__ = "static" if name == "STATIC" else "evid"
        res[name] = evaluate(S, dec)
        res[name]["auc"] = auc([p if p is not None else 0.5 for p in P], [t["label"] for t in S])
    out["policies"] = res
    os.makedirs("results/L3/ar13/A", exist_ok=True)
    json.dump(out, open("results/L3/ar13/A/evidence.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
