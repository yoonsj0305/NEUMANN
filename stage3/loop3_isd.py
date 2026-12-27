"""Policies A-E and Oracle on the counterfactual intervention table (results/LOOP3/RI_V3_DEV_CONTRACT.md, frozen)."""
import json, glob, random, statistics as st
IV = ("OBS", "REP", "INT", "REV", "RER")
MAX_TRIES = 2
states = []
for f in sorted(glob.glob("results/LOOP3/ri3_dev/ISD_*_s?.json")):
    d = json.load(open(f))
    for r in d.get("isd", []):
        fe = r["features"]
        sig = tuple(bool(fe[k]) for k in ("revoked_before", "overfit_seen", "exhausted_no_match", "ambiguous_last",
                                          "has_fix_proposals"))
        states.append({"dom": d["domain"], "seed": d["seed"], "fam": r["family"], "sig": sig,
                       "ok": {k: r["results"][k]["audit_exact"] for k in IV},
                       "cpu": {k: r["results"][k]["cpu"] for k in IV}})
resolvable = [s for s in states if any(s["ok"].values())]


class Est:
    def __init__(self):
        self.g = {k: [0, 0, 0.0] for k in IV}          # successes, tries, cpu
        self.c = {}

    def score(self, k, sig=None, contextual=False):
        def sc(t):
            s_, n_, c_ = t
            rate = (s_ + 1) / (n_ + 2)
            mc = (c_ + 30.0) / (n_ + 1)                 # prior mean cost 30 s
            return rate / mc, n_
        g, ng = sc(self.g[k])
        if not contextual or sig is None:
            return g
        t = self.c.get((sig, k))
        if t is None:
            return g
        cs_, n = sc(t)
        w = n / (n + 2)
        return w * cs_ + (1 - w) * g

    def update(self, k, sig, ok, cpu):
        for key, tab in ((k, self.g), ((sig, k), self.c)):
            t = tab.setdefault(key, [0, 0, 0.0])
            t[0] += ok; t[1] += 1; t[2] += cpu


def run_policy(order_fn, seq, learn=None):
    succ, cpu = 0, 0.0
    for s in seq:
        order = order_fn(s)
        for k in order[:MAX_TRIES]:
            cpu += s["cpu"][k]
            if learn:
                learn(s, k)
            if s["ok"][k]:
                succ += 1; break
    return succ, cpu


def evaluate(seq, rng):
    out = {}
    out["A"] = run_policy(lambda s: list(IV), seq)
    out["B"] = run_policy(lambda s: rng.sample(list(IV), len(IV)), seq)
    eC = Est()
    out["C"] = run_policy(lambda s: sorted(IV, key=lambda k: (-eC.score(k), IV.index(k))), seq,
                          lambda s, k: eC.update(k, None, s["ok"][k], s["cpu"][k]))
    eD = Est()
    out["D"] = run_policy(lambda s: sorted(IV, key=lambda k: (-eD.score(k, s["sig"], True), IV.index(k))), seq,
                          lambda s, k: eD.update(k, s["sig"], s["ok"][k], s["cpu"][k]))
    out["E"] = out["A"]                                 # D with learning removed = its prior order = A
    ests = {}
    def dw_order(s):
        e = ests.setdefault(s["dom"], Est())
        return sorted(IV, key=lambda k: (-e.score(k, s["sig"], True), IV.index(k)))
    def dw_learn(s, k):
        ests.setdefault(s["dom"], Est()).update(k, s["sig"], s["ok"][k], s["cpu"][k])
    out["D_within"] = run_policy(dw_order, seq, dw_learn)
    orc_s, orc_c = 0, 0.0
    for s in seq:
        good = [k for k in IV if s["ok"][k]]
        if good:
            k = min(good, key=lambda k: s["cpu"][k]); orc_s += 1; orc_c += s["cpu"][k]
        else:
            orc_c += min(s["cpu"].values())
    out["Oracle"] = (orc_s, orc_c)
    return out


rng = random.Random(20261209)
agg = {}
for p in range(50):
    seq = list(states); rng.shuffle(seq)
    for k, (s_, c_) in evaluate(seq, random.Random(p)).items():
        agg.setdefault(k, []).append((s_, c_))
res = {k: {"succ": round(st.mean(a for a, _ in v), 2), "cpu": round(st.mean(b for _, b in v), 1),
           "cpu_per_succ": round(st.mean(b for _, b in v) / max(1e-9, st.mean(a for a, _ in v)), 1)} for k, v in agg.items()}
solo = {k: {"succ": sum(s["ok"][k] for s in states), "cpu": round(sum(s["cpu"][k] for s in states), 1)} for k in IV}
c0 = len(resolvable) >= 20
D, A, B, C, E = (res[x] for x in ("D", "A", "B", "C", "E"))
c1 = D["succ"] >= max(A["succ"], B["succ"], C["succ"])
c2 = D["cpu_per_succ"] <= 0.9 * min(A["cpu_per_succ"], B["cpu_per_succ"], C["cpu_per_succ"])
c3 = D["succ"] > E["succ"] or (D["succ"] == E["succ"] and D["cpu_per_succ"] <= 0.9 * E["cpu_per_succ"])
verdict = "UNKNOWN (sample)" if not c0 else ("pass" if (c1 and c2 and c3) else "fail")
out = {"n_states": len(states), "n_resolvable": len(resolvable), "policies": res, "solo": solo,
       "criteria": {"0_sample": c0, "1_resolve": c1, "2_cost": c2, "3_learning_causal": c3}, "L1_dev": verdict,
       "states": states}
json.dump(out, open("results/LOOP3/ri3_dev_verdict.json", "w"), indent=1)
print(json.dumps({k: out[k] for k in ("n_states", "n_resolvable", "policies", "solo", "criteria", "L1_dev")}, indent=1))
