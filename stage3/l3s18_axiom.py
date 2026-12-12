"""L3-SR18 (contract results/L3/L3_SR18_CONTRACT.md): minimal verification policies, no fixed error value V.
N: the minimum-scale input of the SR15 pool (1 query), then SR15 competitor / undefinedness analysis.
E: both ends of the pool's scale range (minimum and maximum, 2 queries), then the same analysis.
Inputs already labelled are not queried again. Refutation rule = SR15. A law that passes keeps Certified Scope =
inputs actually checked; nothing is claimed beyond them."""
import time
import l3s7_axiom as S7, l3s15_axiom as C15, l3s16_axiom as C16


def critique_ends(spec, obs, dom, units=None, both=False):
    t0 = time.process_time()
    pool, m_obs, top = C16.pool_of(obs, dom)
    sweep = C16.even(pool, C16.K)
    ends = [sweep[0], sweep[-1]] if both else [sweep[0]]
    cx, q, limits = C16._check(S7.predictor(spec), obs, ends, m_obs)
    state = {"ends": len(ends), "defined_scope_limits": limits}
    if cx is not None:
        return C16._out(cx, len(ends), q, ends, state | {"state": "refuted at a range end"}, t0)
    c = C15.critique(spec, obs, dom, units)
    c["points"] += len(ends); c["queries"] += q
    c["state"] = state | {"state": "ends passed; analysis: " + c["state"]["state"], "analysis": c["state"]}
    c["cpu"] = round(time.process_time() - t0, 3)
    return c
