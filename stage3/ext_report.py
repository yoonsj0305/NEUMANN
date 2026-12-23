"""Tables of the external failure audit: classes of ext_audit.py against what the recorded runs solved. Reads recorded files only.
  python3 ext_report.py        -> results/L3/ext/report.json"""
import collections, json, os, sys
import ext_audit as X
L3, C = X.L3, ("budget", "longer", "information", "lags", "range"); j = lambda f: json.load(open(os.path.join(L3, f)))


def verdicts():
    """{set: {id: (solved, answered wrong)}} of the arm named in the set's title"""
    V = {}; T = j("abs/truth.json")
    for title, key in (("ABS 평가 (지식 없음)", ("RESET", 0)), ("ABS 평가 (추상화 n=80)", ("ABS", 80))):
        V["ABS", title] = d = {}
        for g in ("E1", "E2", "E3", "E4", "E5"):
            rows = next(e["rows"] for e in j(f"abs/runs/eval_{g}.json") if (e["arm"], e["n"]) == key)
            for r in rows: ok = r["p"][0] == T[g]["problems"][r["id"]]["judged"]; d[r["id"]] = (ok, r["p"][0] is not None and not ok)
    V["ABS", "ABS 학습 (지식 없음)"] = d = {}
    for g in ("E1", "E2", "E3", "E4", "E5"):
        for r in j(f"abs/runs/learn_{g}.json")["RESET"]["tasks"]: ok = r["p"] == T[g]["problems"][r["id"]]["judged"]; d[r["id"]] = (ok, r["p"] is not None and not ok)
    F, S = j("sep/sep_fit.json"), j("sep/sep_truth.json"); done = set(X.load("SEP")); F = {s: v for s, v in F.items() if all(o["id"] in done for o in v)}      # streams audited completely
    for kind in ("LINK", "NAT"):
        V["SEP", f"분리 시험 {kind} (지식 없음)"] = d = {}
        for s in F:
            if s.startswith(kind):
                J = {o["id"]: t["judged"] for o, t in zip(F[s], S[s])}
                for r in j(f"knowval/runs/{s}_C2c_1.json")["rows"]: p = r["NONE"]["p"]; d[r["id"]] = (p == J[r["id"]], p is not None and p != J[r["id"]])
    V["AR55", "AR55 점화식 (STDSELF)"] = {r["name"]: (r["verdict"] == "VERIFIED", r["verdict"] == "WRONG") for r in j("ar55/runs/F1.json") if r["arm"] == "STDSELF"}
    A = {r["id"]: r for r in map(json.loads, open(os.path.join(L3, "ar56/audit_0of1.jsonl")))}
    V["AR56", "AR56 미해결 102"] = {a: (False, False) for a in A}; V["AR56", "AR56 중 미확정 52"] = {a: (False, False) for a, r in A.items() if r["class"] == "undetermined"}
    for s, f, t in (("AR58", "ar58/runs/REL_ML.json", "AR58 관련 흐름 (ML)"), ("AR58", "ar58/runs/UNREL_ML.json", "AR58 무관 흐름 (ML)"), ("AR59", "ar59/runs/REL59_RETAIN.json", "AR59a REL59 (RETAIN)"),
                    ("AR59", "ar59/runs/HID59_RETAIN.json", "AR59a HID59 (RETAIN)"), ("AR59", "ar59/runs/UNREL59_RETAIN.json", "AR59a UNREL59 (RETAIN)")):
        V[s, t] = {r["id"]: (r["verdict"] == "VERIFIED", r["verdict"] == "WRONG") for r in j(f)["rows"]}
    return V


if __name__ == "__main__":
    out, audits = {}, {s: X.load(s) for s in ("ABS", "SEP", "AR55", "AR56", "AR58", "AR59")}
    for (s, title), d in verdicts().items():
        R = audits[s]; d = {a: v for a, v in d.items() if a in R}; miss = [a for a, v in d.items() if not v[0]]; c = collections.Counter(R[a]["class"] for a in miss); ok = collections.Counter(R[a]["class"] for a, v in d.items() if v[0])
        out[title] = {"problems": len(d), "solved": len(d) - len(miss), "solved by class": dict(ok), "missed": len(miss), "missed by class": {k: c[k] for k in C}, "wrong answers": sum(v[1] for v in d.values()), "wrong by class": dict(collections.Counter(R[a]["class"] for a in d if d[a][1]))}
        print(title, out[title])
    A = {r["id"]: r for r in map(json.loads, open(os.path.join(L3, "ar56/audit_0of1.jsonl")))}; R = audits["AR56"]

    def old(l): return "information" if l["futures"] >= 2 else "computation" if l["good"] else "expressivity" if not l["total"] and l["complete"] else "undetermined"
    out["AR56 rule, size 5 completed"] = dict(collections.Counter(f"{A[a]['class']} -> {old(R[a]['A'][0])}" for a in A)); print(out["AR56 rule, size 5 completed"])
    size = collections.Counter(min(l["good_min"] for l in r["A"] if l["good"]) for r in audits["ABS"].values() if any(l["good"] for l in r["A"])); out["ABS external: smallest right structure"] = dict(sorted(size.items())); print(size)
    out["levels completed"] = [sum(all(l["complete"] for l in r["A"]) for R in audits.values() for r in R.values()), sum(len(R) for R in audits.values())]; print(out["levels completed"])
    json.dump(out, open(os.path.join(X.OUT, "report.json"), "w"), ensure_ascii=False, indent=1)
