"""L3-SR17 (contract results/L3/L3_SR17_CONTRACT.md): one resource budget for self-verification.
Every verification action has a price in one unit (CPU seconds; a query costs LAMBDA seconds) and an expected yield
(probability that it refutes the law), estimated from the session's own refutation history for the law's risk class
(premise used beyond its certified scale, or not). Actions run in order of price per yield and only while
yield x V >= price; the first refutation stops the law's verification (the search then runs again as before).
Actions: m = the minimum-scale input of the SR15 pool (1 query); c = SR15 competitor / undefinedness analysis;
s = the remaining 15 inputs of the SR16 standard sweep."""
import time
import l3s7_axiom as S7, l3s13_axiom as K13, l3s15_axiom as C15, l3s16_axiom as C16

V = 10.0                       # value of one prevented error, CPU-second equivalent (pre-registered)


class Budget:
    def __init__(self, price):
        self.price = float(price)                      # CPU seconds per oracle query
        self.hist = {}                                 # (action, risk) -> [refutations, uses]
        self.cost = {"c": [0.0, 0.0, 0]}               # c: [cpu sum, query sum, uses] (shared estimate)
        self.log = []

    def yield_(self, a, k):
        r, n = self.hist.get((a, k), [0, 0])
        return (r + 1) / (n + 2)

    def price_of(self, a):
        if a == "m":
            return self.price
        if a == "s":
            return 15 * self.price
        cpu, q, n = self.cost["c"]
        return (cpu / n if n else 0.1) + self.price * (q / n if n else 1.0)

    def record(self, a, k, refuted):
        h = self.hist.setdefault((a, k), [0, 0]); h[0] += int(refuted); h[1] += 1


def critique_priced(spec, obs, dom, units, budget):
    t0 = time.process_time()
    pool, m_obs, top = C16.pool_of(obs, dom)
    sweep = C16.even(pool, C16.K)
    k = "premise" if C15.premise_beyond(spec, units, top) else "own"
    pred = S7.predictor(spec)
    q0 = obs.queries
    order = sorted("mcs", key=lambda a: (budget.price_of(a) / budget.yield_(a, k), a))
    done, cx, limits, points = [], None, [], 0
    for a in order:
        y, p = budget.yield_(a, k), budget.price_of(a)
        if y * V < p:
            done.append((a, "skipped", round(y, 3), round(p, 4))); continue
        if a == "m":
            c, _, lim = C16._check(pred, obs, sweep[:1], m_obs); points += 1; limits += lim
        elif a == "s":
            c, _, lim = C16._check(pred, obs, sweep[1:], m_obs); points += len(sweep) - 1; limits += lim
        else:
            tc, qc = time.process_time(), obs.queries
            r = C15.critique(spec, obs, dom, units)
            cst = budget.cost["c"]; cst[0] += time.process_time() - tc; cst[1] += obs.queries - qc; cst[2] += 1
            c = r["cx"]; points += r["points"]
        budget.record(a, k, c is not None)
        done.append((a, "refuted" if c is not None else "passed", round(y, 3), round(p, 4)))
        if c is not None:
            cx = c; break
    state = {"state": "refuted" if cx is not None else ("all actions skipped" if all(d[1] == "skipped" for d in done) else "passed run actions"),
             "risk": k, "actions": done, "defined_scope_limits": limits}
    budget.log.append({"risk": k, "actions": done})
    return {"refuted": cx is not None, "cx": cx, "points": points, "queries": obs.queries - q0, "neighbours_consistent": 0,
            "max_scale": None, "state": state, "cpu": round(time.process_time() - t0, 3)}
