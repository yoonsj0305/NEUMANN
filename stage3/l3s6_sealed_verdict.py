"""Pre-registered answer rule of the sealed evaluation (contract L3_SR6_SEALED_CONTRACT.md); reads the two evaluator
outputs, computes nothing new about the attempts."""
import json
from collections import Counter
rows = json.load(open("results/L3/sr6_sealed/evaluation.json"))
ri = json.load(open("results/L3/sr6_sealed/ri_same_criterion.json"))
N = 92
def c(arm, out="VERIFIED", dom=None):
    return sum(1 for r in rows if r["arm"] == arm and r["outcome"] == out and (dom is None or r["domain"] == dom))
ri_v = sum(r["outcome"] == "VERIFIED" for r in ri)
S1 = c("E2", "WRONG") == 0
S2 = c("E2") >= c("B") and c("E2") >= ri_v
S3 = c("E2") >= 67
v = {"S1 E2 WRONG = 0": S1, "S2 E2 VERIFIED >= B and >= RI": S2, "S3 E2 VERIFIED >= 67/92": S3,
     "answer": "예" if S1 and S2 and S3 else "아니오",
     "verified": {a: c(a) for a in ("B", "E1", "E2", "E4")} | {"RI": ri_v},
     "wrong": {a: c(a, "WRONG") for a in ("B", "E1", "E2", "E4")} | {"RI": sum(r["outcome"] == "WRONG" for r in ri)},
     "by_domain": {a: {d: dict(Counter(r["outcome"] for r in rows if r["arm"] == a and r["domain"] == d))
                       for d in ("nat", "list", "rel")} for a in ("B", "E1", "E2", "E4")},
     "ri_by_domain": {d: dict(Counter(r["outcome"] for r in ri if r["domain"] == d)) for d in ("nat", "list", "rel")},
     "RI_upper_bound_if_timed_out_claims_were_all_verified": ri_v + sum(1 for r in ri if r.get("claimed_solved_in_log")),
     "ri_unknown_timeout": sum(1 for r in ri if r.get("note", "").startswith("timeout")),
     "E2_constant_laws": sorted({(r["domain"], r["family"], r["seed"], r["c_value"]) for r in rows
                                 if r["arm"] == "E2" and r["constant"]}, key=repr)}
json.dump(v, open("results/L3/sr6_sealed/verdict.json", "w"), indent=1, default=str)
print(json.dumps(v, indent=1, ensure_ascii=False, default=str))
