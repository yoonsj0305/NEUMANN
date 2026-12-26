"""Tables of SEPARATION.md from the raw analysis files (results/L3/phaseC/sep). Used development data; no judgment."""
import collections, json, os
import l3pc_sep as A
D = os.path.join(A.OUT, "runs")
FS, SS, C = (0.05, 0.15, 0.5, 1, 2, 4), A.STREAMS, {}
path = lambda s, c, r, f: os.path.join(D, f"{s}_{c}_{r}_x{f:g}.json")


def G(s, c, r, f):
    k = (s, c, r, f)
    if k not in C:
        d = json.load(open(path(*k))); v = A.verdicts(s, d["tasks"])
        d["ok"] = {i for i, x in v.items() if x == "VERIFIED"}; d["bad"] = {i for i, x in v.items() if x == "WRONG"}
        C[k] = d
    return C[k]


have = lambda c, r, f: all(os.path.exists(path(s, c, r, f)) for s in SS)
out = {}
# T1 rules x budgets
T1 = {}
for c, r in (("C2c", "NK"), ("C2c", "F0"), ("C2c", "E"), ("C2c", "V0"), ("C2c", "V1"), ("C2c", "FA"), ("C5", "NK"), ("C5", "F0"), ("C5", "E"), ("C5", "EU"), ("C5s0", "V0")):
    for f in FS:
        if have(c, r, f):
            g, b = [G(s, c, r, f) for s in SS], [G(s, "C2c", "F0", f) for s in SS]
            both = [(x, y) for x, y in zip(g, b)]
            sol = [sum(t["apps"] for t in x["tasks"] if t["id"] in x["ok"] & y["ok"]) for x, y in both], [sum(t["apps"] for t in y["tasks"] if t["id"] in x["ok"] & y["ok"]) for x, y in both]
            T1[f"{c} {r} x{f:g}"] = {"solved": sum(len(x["ok"]) for x in g), "wrong": sum(len(x["bad"]) for x in g), "apps": sum(x["applications"] for x in g),
                                     "vs_C4": round(sum(x["applications"] for x in g) / sum(y["applications"] for y in b), 3), "solved_work_vs_C4": round(sum(sol[0]) / sum(sol[1]), 3),
                                     "lost": [(s, i) for s, x, y in zip(SS, g, b) for i in sorted(y["ok"] - x["ok"])], "gained": [(s, i) for s, x, y in zip(SS, g, b) for i in sorted(x["ok"] - y["ok"])],
                                     "new_wrong": [(s, i) for s, x, y in zip(SS, g, b) for i in sorted(x["bad"] - y["bad"])],
                                     "formed_tables": None if r == "NK" else sum(m["kind"] != "law" for x in g for m in x["meta"].values())}
out["T1_rules"] = T1
# T2 what knowledge gives and costs
T2 = {}
for c, r in (("C2c", "F0"), ("C5", "F0"), ("C5", "E")):
    for f in FS:
        q = [[0, 0, 0, 0] for _ in range(4)]; kp = km = 0
        for s in SS:
            a, b = G(s, c, r, f), G(s, c, "NK", f); n = len(a["tasks"]); kp += len(a["ok"] - b["ok"]); km += len(b["ok"] - a["ok"])
            for i, (x, y) in enumerate(zip(a["tasks"], b["tasks"])):
                z = q[min(3, 4 * i // n)]; z[0] += x["id"] in a["ok"]; z[1] += y["id"] in b["ok"]; z[2] += x["apps"]; z[3] += y["apps"]
        T2[f"{c} {r} x{f:g}"] = {"only_with": kp, "only_without": km, "work_with_over_without": round(sum(z[2] for z in q) / sum(z[3] for z in q), 3),
                                 "by_quartile": [round(z[2] / z[3], 2) for z in q], "solved_by_quartile": [z[:2] for z in q]}
out["T2_knowledge"] = T2
# T3 census at 1x
T3 = {}
for c in ("C2c", "C5"):
    n = collections.Counter(); ex = []
    for s in SS:
        for t in G(s, c, "F0", 1)["tasks"]:
            n["tasks"] += 1
            if t["struct"]:
                n["with structure"] += 1; n["residual structure"] += t["struct"].startswith("R"); n[">=2 improvements"] += len(t["inc"]) >= 2
                for k in ("F0", "FI", "FA"):
                    n["tables " + k] += t["n"][k]
                n["tasks explaining unused tables"] += t["n"]["FA"] > t["n"]["F0"]
                if t["n"]["FI"] > t["n"]["F0"]:
                    n["tasks dropping tables at a replacement"] += 1; ex.append((s, t["id"], [x[2] for x in t["inc"]]))
    T3[c] = {**n, "dropping": ex}
m = collections.Counter(); u = collections.Counter()
for s in SS:
    for v in G(s, "C2c", "F0", 1)["meta"].values():
        m[v["kind"]] += 1; u[v["kind"]] += bool(v["used_by"])
T3["kept items at 1x (C-4)"] = {"items": dict(m), "ever used by a later structure": dict(u),
                                "mean active": round(sum(t["active"] for s in SS for t in G(s, "C2c", "F0", 1)["tasks"]) / sum(len(G(s, "C2c", "F0", 1)["tasks"]) for s in SS), 1),
                                "share of work opened by knowledge": round(sum(t["know_apps"] for s in SS for t in G(s, "C2c", "F0", 1)["tasks"]) / sum(G(s, "C2c", "F0", 1)["applications"] for s in SS), 3)}
out["T3_census"] = T3
# T4 budgets and engines from one state
B = ("0.25", "0.5", "1", "2", "4", "8"); n = collections.Counter(); why = collections.Counter(); miss = []
for s in SS:
    for r in json.load(open(os.path.join(A.OUT, f"a3_{s}.json"))):
        for a, b in zip(B, B[1:]):
            x, y = r["runs"][f"C2c {a}"], r["runs"][f"C2c {b}"]
            if x["struct"] is None:
                continue
            n["doublings with a structure"] += 1; n["doublings with formed tables"] += bool(x["F0"]); n["structure lost"] += y["struct"] is None
            n["FI loses a table"] += bool(set(x["FI"]) - set(y["FI"]))
            lost = set(x["F0"]) - set(y["F0"])
            if lost:
                n["F0 loses a table"] += 1
                why[("same size" if y["size"] == x["size"] else "smaller") + (", replaced" if lost <= set(y["FI"]) else ", still explained but not chosen" if lost <= set(y["FA"]) else ", not generated")] += 1
        for f in B:
            x, y = r["runs"][f"C2c {f}"], r["runs"][f"C5 {f}"]
            if x["struct"] is None:
                continue
            n["same state pairs"] += 1; n["C5 lost structure"] += y["struct"] is None; n["C5 larger"] += y["size"] is not None and y["size"] > x["size"]; n["C5 smaller"] += y["size"] is not None and y["size"] < x["size"]
            n["C-4 tables missing in C5 F0"] += bool(set(x["F0"]) - set(y["F0"])); n["C-4 tables missing in C5 FI"] += bool(set(x["F0"]) - set(y["FI"]))
            n["tables explained in C-4 but not in C5 (pairs)"] += bool(set(x["FA"]) - set(y["FA"]))
            if set(x["F0"]) - set(y["F0"]):
                miss.append((s, r["id"], f, "kept by FI" if not set(x["F0"]) - set(y["FI"]) else "NOT kept by FI"))
out["T4_same_state"] = {**n, "why F0 loses tables at a doubled budget": dict(why), "C-4 tables missing in C5 F0 at": miss}
# T5 preservation or generation
base = {(s, i) for s in SS for i in G(s, "C2c", "F0", 1)["ok"]}; total = sum(len(G(s, "C2c", "F0", 1)["tasks"]) for s in SS)
pres = {(s, i) for c, r in (("C2c", "E"), ("C2c", "V0"), ("C2c", "V1"), ("C2c", "FA"), ("C5", "E"), ("C5s0", "V0")) for s in SS for i in G(s, c, r, 1)["ok"]} - base
more = {(s, i) for s in SS for i in G(s, "C2c", "F0", 4)["ok"]} - base
nk = {(s, i) for f in (1, 2, 4) for s in SS for i in G(s, "C2c", "NK", f)["ok"]} - base
out["T5_what_unsolved_tasks_need"] = {"tasks": total, "solved by C-4 at 1x": len(base), "not solved": total - len(base), "solved by keeping more (any rule, 1x)": sorted(pres),
                                      "solved by 4x budget": len(more), "solved without knowledge at 1-4x": len(nk), "never solved in any of these runs": total - len(base | pres | more | nk)}
# T6 moving work between paths, and by kind of stream
tag = lambda c, r: {t: sum(G(s, c, r, 1)["per_tag"].get(t, [0, 0])[1] for s in SS) for t in ("tiny", "main", "concept")}
out["T6_paths_1x"] = {"C-4": tag("C2c", "F0"), "C5": tag("C5", "F0"), "C5+E": tag("C5", "E")}
lk, un = ("REL", "REV", "REL59", "HID59"), ("UNREL", "UNREL59")
out["T6_by_kind"] = {k: {f"x{f:g}": round(sum(G(s, "C5", "E", f)["applications"] for s in g) / sum(G(s, "C2c", "F0", f)["applications"] for s in g), 3) for f in FS} for k, g in (("related streams", lk), ("unrelated streams", un))}
json.dump(out, open(os.path.join(A.OUT, "summary.json"), "w"), indent=1, ensure_ascii=False)
if __name__ == "__main__":
    for k, v in T1.items():
        print(k, {x: (y if not isinstance(y, list) else len(y)) for x, y in v.items()})
    for k in ("T2_knowledge", "T3_census", "T4_same_state", "T5_what_unsolved_tasks_need", "T6_paths_1x", "T6_by_kind"):
        print(k)
        for a, b in out[k].items():
            print("   ", a, b)
