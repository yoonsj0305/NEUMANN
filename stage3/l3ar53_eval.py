"""AR53 evaluation (contract results/L3/L3_AR53_CONTRACT.md). Reads runs only."""
import json, collections, io, contextlib, ast
with contextlib.redirect_stdout(io.StringIO()):
    from l3ar47b_eval import REG, creg

A = "results/L3/ar53"
rows = lambda p: {e["name"]: e for e in json.load(open(p))}
def con(p):
    try:
        return json.load(open(p))
    except FileNotFoundError:
        return []
V = lambda e: e["verdict"] == "VERIFIED"
W = lambda e: e["verdict"] == "WRONG"
cpu = lambda e: e["worker_task_cpu"] or 0
dep = lambda n: int(n.split("-d")[-1])
S = {a: rows(f"{A}/runs/S19_{a}.json") for a in ("C29R", "N53", "N53SCAN", "N53NOVOCAB", "STD", "STDLIB")}
CON = {a: con(f"{A}/runs/S19_{a}_consolidation.json") for a in S}
O = {a: rows(f"{A}/runs/OEIS53_{a}.json") for a in ("C29R", "N53", "STD")}
D = range(1, 6)
sv = lambda a, d: sum(V(e) for n, e in S[a].items() if dep(n) == d)
dc = lambda a, d: sum(cpu(e) for n, e in S[a].items() if dep(n) == d) + sum(c.get("cpu", 0) or 0 for c in CON[a] if c.get("gen") == d)
life = lambda a, d: sum(dc(a, k) for k in range(1, d + 1))


def R(a, d, base="STD"):
    s = sv(base, d)
    e_b = max(s, 1) / max(dc(base, d), 1e-9)
    e_a = sv(a, d) / max(life(a, d), 1e-9)
    return round(e_a / e_b, 2), s == 0


out = {"S19": {a: {"solved_by_depth": [sv(a, d) for d in D], "cpu_by_depth": [round(dc(a, d), 2) for d in D],
                   "wrong": [n for n in S[a] if W(S[a][n])]} for a in S}}
out["R"] = {a: {d: R(a, d) for d in D} for a in ("N53", "N53SCAN", "N53NOVOCAB")}
out["a_R4"] = {"R4": R("N53", 4), "ok": R("N53", 4)[0] >= 100}
rs = [R("N53", d)[0] for d in D]
out["b_scaling"] = {"R": rs, "ok": all(rs[i + 1] > rs[i] for i in range(4))}
out["c_without_index"] = {"R4": R("N53SCAN", 4), "ok": R("N53SCAN", 4)[0] >= 100}
so = {a: sum(map(V, O[a].values())) for a in O}
out["d_external"] = {"solved": so, "cpu": {a: round(sum(map(cpu, O[a].values())), 2) for a in O},
                     "wrong": {a: [n for n in O[a] if W(O[a][n])] for a in O},
                     "solved_names": {a: [n for n in O[a] if V(O[a][n])] for a in O}, "ok": so["N53"] >= so["STD"]}
nw = [n for n in S["C29R"] if W(S["N53"][n]) and not W(S["C29R"][n])] + [n for n in O["C29R"] if W(O["N53"][n]) and not W(O["C29R"][n])]
rl, rnw = [], []
for s in REG:
    c0, c1 = rows(f"{creg(s)}/{s}_C29R.json"), rows(f"{A}/runs_reg/{s}_N53.json")
    rl += [[s, n, c1[n]["verdict"]] for n in c0 if V(c0[n]) and not V(c1[n])]
    rnw += [[s, n, c0[n]["verdict"]] for n in c0 if W(c1[n]) and not W(c0[n])]
out["e_safety"] = {"new_wrong": nw, "REG_loss": rl, "REG_new_wrong": rnw,
                   "REG_loss_by_kind": dict(collections.Counter((x[2]) for x in rl)), "ok": not nw and not rl and not rnw}
eff = {}
for d in D:
    eff[d] = {"vocab_engine (N53 vs NOVOCAB, depth cpu)": [round(dc("N53", d), 2), round(dc("N53NOVOCAB", d), 2), sv("N53", d), sv("N53NOVOCAB", d)],
              "vocab_std (STDLIB vs STD)": [round(dc("STDLIB", d), 2), round(dc("STD", d), 2), sv("STDLIB", d), sv("STD", d)],
              "search (N53 vs STDLIB)": [round(dc("N53", d), 2), round(dc("STDLIB", d), 2)],
              "index (N53 vs N53SCAN)": [round(dc("N53", d), 2), round(dc("N53SCAN", d), 2)]}
sizes = collections.defaultdict(list)
for n, e in S["STD"].items():
    sizes[dep(n)].append(e.get("size"))
out["f_report"] = {"effects_by_depth": eff, "std_found_size_by_depth": dict(sizes),
                   "N53_forms": dict(collections.Counter((e.get("spec") or {}).get("form") for e in S["N53"].values()))}
out["answer_yes"] = all(out[k]["ok"] for k in ("a_R4", "b_scaling", "c_without_index", "d_external", "e_safety"))
for k, v in out.items():
    print(k, json.dumps(v, default=str))
json.dump(out, open(f"{A}/summary.json", "w"), indent=1, default=str)
