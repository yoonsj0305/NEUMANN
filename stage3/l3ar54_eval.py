"""AR54 evaluation (contract results/L3/L3_AR54_CONTRACT.md). Reads runs only."""
import json, collections, io, contextlib, subprocess
with contextlib.redirect_stdout(io.StringIO()):
    from l3ar47b_eval import REG, creg
A = "results/L3/ar54"
rows = lambda p: {e["name"]: e for e in json.load(open(p))}
V = lambda e: e["verdict"] == "VERIFIED"
W = lambda e: e["verdict"] == "WRONG"
cpu = lambda e: e.get("worker_task_cpu") or 0
lines = lambda fs: sum(sum(1 for _ in open(f)) for f in fs)
out = {}
m = lines(["l3m54.py", "l3substrate.py"])
out["a_simplify"] = {"M54S_lines": m, "M54_lines": lines(["l3m54.py"]), "C29R_engine_lines": 6581, "ratio": round(m / 6581, 3), "ok": m <= 0.25 * 6581}
c_ver = c_wr = m_ver = m_wr = 0
lost = collections.Counter(); gained = 0; regd = collections.Counter()
for s in REG:
    c0, c1 = rows(f"{creg(s)}/{s}_C29R.json"), rows(f"{A}/runs_reg/{s}_M54S.json")
    for n in c0:
        c_ver += V(c0[n]); c_wr += W(c0[n]); m_ver += V(c1[n]); m_wr += W(c1[n])
        if V(c0[n]) and not V(c1[n]):
            lost[((c0[n].get("spec") or {}).get("form"), c0[n]["domain"])] += 1
        if V(c1[n]) and not V(c0[n]):
            gained += 1
        regd[c1[n].get("decided")] += 1
out["b_preserve"] = {"C29R": [c_ver, c_wr], "M54S": [m_ver, m_wr], "ratio": round(m_ver / c_ver, 3), "lost_by_C29R_form": {f"{k[0]}/{k[1]}": v for k, v in lost.most_common()},
                     "gained": gained, "decided": dict(regd), "ok": m_ver >= 0.9 * c_ver and m_wr <= c_wr}
O = {a: rows(f"{A}/runs/OEIS54_{a}.json") for a in ("C29R", "M54", "M54S", "STD")}
so = {a: sum(map(V, R.values())) for a, R in O.items()}
wo = {a: sum(map(W, R.values())) for a, R in O.items()}
out["c_external"] = {"solved": so, "wrong": wo, "cpu": {a: round(sum(map(cpu, R.values())), 1) for a, R in O.items()},
                     "solved_names": {a: sorted(n[7:] for n, e in R.items() if V(e)) for a, R in O.items()},
                     "wrong_names": {a: sorted(n[7:] for n, e in R.items() if W(e)) for a, R in O.items()},
                     "ok": so["M54S"] > so["C29R"] and so["M54S"] > so["STD"] and wo["M54S"] <= max(wo["C29R"], wo["STD"])}
S19 = {a: rows(f"{A}/runs/S19_{a}.json") for a in ("M54", "M54S")}
S19C = rows("results/L3/ar53/runs/S19_C29R.json")
S18 = {a: rows(f"{A}/runs/S18_{a}.json") for a in ("M54", "M54S")}
S18R = {a: rows(f"results/L3/ar52/runs/S18_{a}.json") for a in ("C29R", "G52", "Q49")}
t19 = lambda R: round(sum(map(cpu, R.values())), 2)
out["d_depth_self"] = {"S19": {a: [sum(map(V, R.values())), t19(R)] for a, R in list(S19.items()) + [("C29R", S19C)]},
                       "S18": {a: [sum(map(V, R.values())), t19(R)] for a, R in list(S18.items()) + list(S18R.items())},
                       "ok": sum(map(V, S19["M54S"].values())) == 50 and t19(S19["M54S"]) <= 2 * t19(S19C) and sum(map(V, S18["M54S"].values())) >= 44}
out["answer_yes"] = all(out[k]["ok"] for k in ("a_simplify", "b_preserve", "c_external", "d_depth_self"))
for k, v in out.items():
    print(k, json.dumps(v))
json.dump(out, open(f"{A}/summary.json", "w"), indent=1)
