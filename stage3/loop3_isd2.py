"""RI v3 policies on the restore-fixed counterfactual table (directive 2026-12-09 20:00, point 5). loop3_isd.py and its
verdict are unchanged. Differences from loop3_isd.py:
  * table directory is an argument (results/LOOP3/ri3_dev_fix by default);
  * the policies LEARN from the policy-observable outcome ("accepted": train/test/valid + verification layers),
    never from the independent audit; resolution is SCORED both ways and reported separately
    (mode "observable": learn from accepted, score audit_exact; mode "audit_feedback": the v3 setting, learn and score
    audit_exact, for the difference);
  * total cost: collector CPU (external supervisor) + table CPU + judge CPU.
Usage: python3 loop3_isd2.py [dir] [out.json]"""
import json, glob, random, statistics as st, sys, time
IV = ("OBS", "REP", "INT", "REV", "RER")
MAX_TRIES = 2
D_DIR = sys.argv[1] if len(sys.argv) > 1 else "results/LOOP3/ri3_dev_fix"
OUT = sys.argv[2] if len(sys.argv) > 2 else D_DIR + "/verdict_observable.json"
t_judge = time.process_time()
states, collect_cpu = [], 0.0
for f in sorted(glob.glob(D_DIR + "/ISD_*_s?.json")):
    d = json.load(open(f))
    try:
        collect_cpu += json.load(open(f.replace(".json", ".sup.json")))["cpu"]
    except Exception:
        pass
    for r in d.get("isd", []):
        fe = r["features"]
        sig = tuple(bool(fe[k]) for k in ("revoked_before", "overfit_seen", "exhausted_no_match", "ambiguous_last",
                                          "has_fix_proposals"))
        states.append({"dom": d["domain"], "seed": d["seed"], "fam": r["family"], "sig": sig,
                       "acc": {k: bool(r["results"][k]["accepted"]) for k in IV},
                       "aud": {k: bool(r["results"][k]["audit_exact"]) for k in IV},
                       "cpu": {k: r["results"][k]["cpu"] for k in IV}})


class Est:
    def __init__(self):
        self.g = {k: [0, 0, 0.0] for k in IV}
        self.c = {}

    def score(self, k, sig=None, contextual=False):
        def sc(t):
            s_, n_, c_ = t
            return ((s_ + 1) / (n_ + 2)) / ((c_ + 30.0) / (n_ + 1)), n_
        g, _ = sc(self.g[k])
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


def run_policy(order_fn, seq, fb, learn=None):
    """stop rule and learning use the feedback key fb; returns (audit-exact resolutions, accepted resolutions,
    accepted-but-audit-wrong stops, cpu)"""
    aud = acc = wrong = 0
    cpu = 0.0
    for s in seq:
        for k in order_fn(s)[:MAX_TRIES]:
            cpu += s["cpu"][k]
            if learn:
                learn(s, k)
            if s[fb][k]:
                acc += s["acc"][k]; aud += s["aud"][k]; wrong += s["acc"][k] and not s["aud"][k]
                break
    return aud, acc, wrong, cpu


def evaluate(seq, rng, fb):
    out = {"A": run_policy(lambda s: list(IV), seq, fb),
           "B": run_policy(lambda s: rng.sample(list(IV), len(IV)), seq, fb)}
    eC = Est()
    out["C"] = run_policy(lambda s: sorted(IV, key=lambda k: (-eC.score(k), IV.index(k))), seq, fb,
                          lambda s, k: eC.update(k, None, s[fb][k], s["cpu"][k]))
    eD = Est()
    out["D"] = run_policy(lambda s: sorted(IV, key=lambda k: (-eD.score(k, s["sig"], True), IV.index(k))), seq, fb,
                          lambda s, k: eD.update(k, s["sig"], s[fb][k], s["cpu"][k]))
    out["E"] = out["A"]
    o_aud = o_acc = 0; o_c = 0.0
    for s in seq:
        good = [k for k in IV if s["aud"][k]]
        if good:
            k = min(good, key=lambda k: s["cpu"][k]); o_aud += 1; o_acc += s["acc"][k]; o_c += s["cpu"][k]
        else:
            o_c += min(s["cpu"].values())
    out["Oracle"] = (o_aud, o_acc, 0, o_c)
    return out


report = {"dir": D_DIR, "n_states": len(states),
          "n_resolvable_audit": sum(any(s["aud"].values()) for s in states),
          "n_resolvable_accepted": sum(any(s["acc"].values()) for s in states),
          "accepted_not_audit": sum(s["acc"][k] and not s["aud"][k] for s in states for k in IV)}
for fb, label in (("acc", "observable_feedback"), ("aud", "audit_feedback")):
    rng = random.Random(20261209)
    agg = {}
    for p in range(50):
        seq = list(states); rng.shuffle(seq)
        for k, v in evaluate(seq, random.Random(p), fb).items():
            agg.setdefault(k, []).append(v)
    res = {}
    for k, v in agg.items():
        a = st.mean(x[0] for x in v); c = st.mean(x[3] for x in v)
        res[k] = {"audit_resolved": round(a, 2), "accepted_resolved": round(st.mean(x[1] for x in v), 2),
                  "accepted_but_audit_wrong": round(st.mean(x[2] for x in v), 2), "table_cpu": round(c, 1),
                  "cpu_per_audit_resolution": round(c / max(1e-9, a), 1)}
    D, A, B, C, E = (res[x] for x in ("D", "A", "B", "C", "E"))
    crit = {"0_sample": report["n_resolvable_audit"] >= 20,
            "1_resolve": D["audit_resolved"] >= max(A["audit_resolved"], B["audit_resolved"], C["audit_resolved"]),
            "2_cost": D["cpu_per_audit_resolution"] <= 0.9 * min(A["cpu_per_audit_resolution"], B["cpu_per_audit_resolution"], C["cpu_per_audit_resolution"]),
            "3_learning_causal": D["audit_resolved"] > E["audit_resolved"] or (D["audit_resolved"] == E["audit_resolved"] and D["cpu_per_audit_resolution"] <= 0.9 * E["cpu_per_audit_resolution"])}
    report[label] = {"policies": res, "criteria": crit,
                     "L1_dev": "UNKNOWN (sample)" if not crit["0_sample"] else ("pass" if all(crit.values()) else "fail")}
report["solo"] = {k: {"audit": sum(s["aud"][k] for s in states), "accepted": sum(s["acc"][k] for s in states),
                      "cpu": round(sum(s["cpu"][k] for s in states), 1)} for k in IV}
report["cost_total"] = {"collector_cpu_supervisor": round(collect_cpu, 1),
                        "judge_cpu": round(time.process_time() - t_judge, 2)}
report["states"] = states
json.dump(report, open(OUT, "w"), indent=1)
print(json.dumps({k: v for k, v in report.items() if k != "states"}, indent=1))
