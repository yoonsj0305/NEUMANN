"""AR51 evaluation (contract results/L3/L3_AR51_CONTRACT.md). Reads runs only."""
import json, collections, io, contextlib, hashlib, random
with contextlib.redirect_stdout(io.StringIO()):
    from l3ar47b_eval import REG, creg
import loop3, l3substrate as Q, l3ar4_ss as SS, l3s5_axiom as X

A = "results/L3/ar51"
rows = lambda p: {e["name"]: e for e in json.load(open(p))}
ARMS = ("C29R", "Q49I", "Q49NOLIB", "I51", "G50I", "G51")
S = {a: rows(f"{A}/runs/S17_{a}.json") for a in ARMS}
CON = {}
for a in ("I51", "G51"):
    try:
        CON[a] = json.load(open(f"{A}/runs/S17_{a}_consolidation.json"))
    except FileNotFoundError:
        CON[a] = []
V = lambda e: e["verdict"] == "VERIFIED"
W = lambda e: e["verdict"] == "WRONG"
cpu = lambda e: e["worker_task_cpu"] or 0
ccpu = lambda a: sum(c.get("cpu", 0) or 0 for c in CON.get(a, []))
life = lambda a: sum(map(cpu, S[a].values())) + ccpu(a)
sv = lambda a: sum(map(V, S[a].values()))
out = {"S17": {a: {"solved": sv(a), "task_cpu": round(sum(map(cpu, S[a].values())), 2), "consolidation_cpu": round(ccpu(a), 2),
                   "lifecycle_cpu": round(life(a), 2), "wrong": [n for n in S[a] if W(S[a][n])],
                   "gen_cpu": [round(sum(cpu(e) for n, e in S[a].items() if f"-g{g}-" in n), 2) for g in (1, 2, 3, 4)]} for a in ARMS}}
out["a_improvement"] = {"I51": round(life("I51"), 2), "Q49I": round(life("Q49I"), 2), "ratio": round(life("I51") / life("Q49I"), 3),
                        "solved": [sv("I51"), sv("Q49I")], "ok": life("I51") <= 0.5 * life("Q49I") and sv("I51") >= sv("Q49I")}
out["b_vs_forgetting"] = {"I51": round(life("I51"), 2), "Q49NOLIB": round(life("Q49NOLIB"), 2), "ratio": round(life("I51") / life("Q49NOLIB"), 3),
                          "solved": [sv("I51"), sv("Q49NOLIB")], "ok": life("I51") <= life("Q49NOLIB") and sv("I51") >= sv("Q49NOLIB")}
# (c) every accepted improvement against its original law on 200 independent points
src = {"S16:" + r["name"]: r["spec"] for r in json.load(open("results/L3/ar50/runs/S16_Q49.json")) if r.get("spec")}
tid = lambda name: "t" + str(int(hashlib.sha256(f"AR1|{name}".encode()).hexdigest(), 16) % 10 ** 12)
for a in ("I51", "G51"):
    for n, e in S[a].items():
        if e.get("spec"):
            src[tid(n)] = e["spec"]
checks = []
for a in ("I51", "G51"):
    for c in CON[a]:
        for l in c.get("log", []):
            if l.get("cost_after") is None:
                continue
            dom = c["dom"]; loop3.set_dom(dom)
            orig = src.get(l["id"])
            r = random.Random(51)
            pts = list(range(0, 120)) + [r.randrange(120, 100000) for _ in range(80)] if dom == "nat" else \
                [tuple(r.randrange(4) for _ in range(r.randint(0, 20))) for _ in range(200)]
            ss = [X._lit(s) for s in l["s"]]
            bases = set().union(*(Q.terminating(s, pts) or set() for s in ss))
            p0 = Q.predictor(orig)
            cand = Q.spec_of(ss, X._lit(l["h"]), {b: p0(b) for b in bases}, 0)
            p1 = Q.predictor(cand)
            dis = [x for x in pts if p0(x) != p1(x)]
            checks.append({"arm": a, "gen": c["gen"], "id": l["id"], "cost": [l["cost_before"], l["cost_after"]], "disagree": len(dis)})
out["c_sound"] = {"improvements": checks, "ok": bool(checks) and all(x["disagree"] == 0 for x in checks)}
rl, rnw = [], []
for s in REG:
    c0, c1 = rows(f"{creg(s)}/{s}_C29R.json"), rows(f"{A}/runs_reg/{s}_I51.json")
    rl += [[s, n, c1[n]["verdict"]] for n in c0 if V(c0[n]) and not V(c1[n])]
    rnw += [[s, n, c0[n]["verdict"]] for n in c0 if W(c1[n]) and not W(c0[n])]
wI, wN = set(out["S17"]["I51"]["wrong"]), set(out["S17"]["Q49NOLIB"]["wrong"])
out["d_safety"] = {"REG_loss": rl, "REG_new_wrong": rnw, "S17_I51_wrong_not_in_NOLIB": sorted(wI - wN), "ok": not rl and not rnw and wI <= wN}
out["e_report"] = {"G51_vs_NOLIB": round(life("G51") / life("Q49NOLIB"), 3), "G51_vs_G50I": round(life("G51") / life("G50I"), 3),
                   "G50I_vs_NOLIB": round(life("G50I") / life("Q49NOLIB"), 3)}
out["answer_yes"] = all(out[k]["ok"] for k in ("a_improvement", "b_vs_forgetting", "c_sound", "d_safety"))
for k, v in out.items():
    print(k, json.dumps(v))
json.dump(out, open(f"{A}/summary.json", "w"), indent=1)
