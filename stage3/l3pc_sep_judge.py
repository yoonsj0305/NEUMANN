"""Independent test of the separation contract -- judge side (never imported by the engine side). Reads the hidden terms.
  python3 l3pc_sep_judge.py          results/L3/sep/runs/*.json  -> results/L3/sep/judgment.json and printed tables
  python3 l3pc_sep_judge.py pilot    the used development streams (program check only)
Rules are those of results/L3/SEP_CONTRACT.md sections 5-7."""
import collections, glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "results/L3/sep")
V, W, U, X = "VERIFIED", "WRONG", "UNSOLVED", "UNKNOWN"
ARMS, FS, JUDGED = ("C-4", "C-5", "C-4S", "C-5S", "RESET-4", "RESET-5"), (0.05, 0.15, 0.5, 1, 4), (1, 4)
KEEP_OF = {"C-4": "RESET-4", "C-4S": "RESET-4", "C-5": "RESET-5", "C-5S": "RESET-5"}


def load(pilot):
    if pilot:
        a, b = json.load(open(os.path.join(HERE, "results/L3/ar58/streams.json"))), json.load(open(os.path.join(HERE, "results/L3/ar59/streams59.json")))
        truth = {s: {o["id"]: o["terms"][16:30] for o in (b if s.endswith("59") else a)[s]} for s in ("REL", "REV", "UNREL", "REL59", "HID59", "UNREL59")}
        src = os.path.join(D, "pilot")
    else:
        t = json.load(open(os.path.join(D, "sep_truth.json"))); truth = {s: {o["id"]: o["judged"] for o in v} for s, v in t.items()}
        src = os.path.join(D, "runs")
    return truth, {s: json.load(open(os.path.join(src, s + ".json"))) for s in truth if os.path.exists(os.path.join(src, s + ".json"))}


def verdict(p, tr, unknown=None):
    return X if unknown else U if p is None else V if p == tr else W


def main(pilot=False):
    truth, data = load(pilot)
    assert set(data) == set(truth), sorted(set(truth) - set(data))     # every frozen stream, or no judgment
    assert all(len(r["tasks"]) == len(truth[k]) for k, d in data.items() for r in d["runs"])
    streams = list(data)
    group = (lambda s: s) if pilot else (lambda s: int(re.sub(r"\D", "", s)))
    link = [s for s in streams if (s in ("REL", "REV", "REL59", "HID59") if pilot else s.startswith("LINK"))]; nat = [s for s in streams if s not in link]
    R = {(s, r["arm"], r["factor"]): r for s in streams for r in data[s]["runs"]}
    VD = {k: {t["id"]: verdict(t["p"], truth[k[0]][t["id"]], t["unk"]) for t in r["tasks"]} for k, r in R.items()}
    T = {k: {t["id"]: t for t in r["tasks"]} for k, r in R.items()}
    work = lambda s, a, f, ids=None: sum(t["a"] for t in R[s, a, f]["tasks"] if ids is None or t["id"] in ids)
    ok = lambda s, a, f: {i for i, v in VD[s, a, f].items() if v == V}
    out = {"streams": {s: len(truth[s]) for s in streams}}

    # ---- solved / wrong / work
    tab = {}
    for f in FS:
        for a in ARMS:
            c = collections.Counter(v for s in streams for v in VD[s, a, f].values())
            tab[f"{a} x{f:g}"] = {"solved": c[V], "wrong": c[W], "unsolved": c[U], "unknown": c[X], "work": sum(work(s, a, f) for s in streams),
                                  "vs C-4": round(sum(work(s, a, f) for s in streams) / sum(work(s, "C-4", f) for s in streams), 4),
                                  "solved by stream": {s: len(ok(s, a, f)) for s in streams}}
    out["table"] = tab

    # ---- P1
    p1 = {}
    for s in streams:
        both = ok(s, "C-4", 1) & ok(s, "C-5S", 1)
        p1[s] = {"both solved": len(both), "solved-task work": round(work(s, "C-5S", 1, both) / max(1, work(s, "C-4", 1, both)), 4), "all work": round(work(s, "C-5S", 1) / work(s, "C-4", 1), 4)}
    path = {t: [sum(R[s, a, 1]["totals"]["per_tag"].get(t, [0, 0])[1] for s in streams) for a in ("C-4", "C-5S")] for t in ("tiny", "main", "concept")}
    ok1 = all(p1[s]["solved-task work"] <= 0.70 and p1[s]["all work"] <= 0.95 for s in link) and all(p1[s]["all work"] <= 1.00 for s in nat) and all(b <= a for a, b in path.values())
    out["P1"] = {"met": ok1, "by stream": p1, "work by search path [C-4, C-5S]": path}

    # ---- P2, P3: the same knowledge state
    p2 = {"pairs": 0, "lost": [], "new wrong": [], "larger": [], "smaller": 0}; p3 = {"pairs with tables": 0, "missing in C-5": [], "missing in C-5S": []}
    for s in streams:
        for f in FS:
            for t, p in zip(R[s, "C-4", f]["tasks"], R[s, "C-4", f]["probes"]):
                a, b = p["C-4"], p["C-5"]; va, vb = verdict(a["p"], truth[s][t["id"]]), verdict(b["p"], truth[s][t["id"]])
                if f in JUDGED:
                    p2["pairs"] += 1
                    if va == V and vb != V: p2["lost"].append((s, t["id"], f))
                    if vb == W and va != W: p2["new wrong"].append((s, t["id"], f))
                    if a["z"] is not None and b["z"] is not None:
                        if b["z"] > a["z"]: p2["larger"].append((s, t["id"], f))
                        p2["smaller"] += b["z"] < a["z"]
                p3["pairs with tables"] += bool(a["F0"])
                if set(a["F0"]) - set(b["F0"]): p3["missing in C-5"].append((s, t["id"], f))
                if set(a["F0"]) - set(b["E"]): p3["missing in C-5S"].append((s, t["id"], f))
    out["P2"] = {"met": not (p2["lost"] or p2["new wrong"] or p2["larger"]), **p2}
    n5, nS = len(p3["missing in C-5"]), len(p3["missing in C-5S"])
    out["P3"] = {"met": nS * 10 <= n5, "count C-5": n5, "count C-5S": nS, **p3}

    # ---- causes (contract section 6)
    CELL = {(s, c["arm"], c["factor"], c["id"]): c for s in streams for c in data[s]["causes"]}
    pos = {s: {t["id"]: i for i, t in enumerate(R[s, "C-4", 1]["tasks"])} for s in streams}
    src = lambda name: re.sub(r"^a:", "", name)[1:].split("_")[0]

    def judge(s, arm, f, i, want, memo):
        """want 'loss' (good = VERIFIED) or 'wrong' (good = not WRONG)"""
        k = (s, arm, f, i, want)
        if k in memo: return memo[k]
        c = CELL[s, arm, f, i]; tr = truth[s][i]
        good = (lambda v: v == V) if want == "loss" else (lambda v: v != W)
        pat = {n: [verdict(x["p"], tr) for x in xs] for n, xs in c["cells"].items()}
        y = lambda n, stable: all(map(good, pat[n])) if stable else good(pat[n][2])
        stable = y("S4/C-4", True)
        if not y("S4/arm", stable): cause = "search"
        else:
            C, UU = y("common/arm", stable), y("union/arm", stable)
            cause = "capacity" if C and not UU else "undetermined" if C and UU else "formation"
        r = {"stream": s, "id": i, "factor": f, "arm": arm, "kind": want, "stable": stable, "cause": cause, "chain": None,
             "patterns": {n: "".join({V: "Y", W: "W", U: "-", X: "?"}[v] for v in p) for n, p in pat.items()}, "added": len(c["added"]), "missing": len(c["missing"])}
        memo[k] = r
        if cause == "formation":
            miss = set(c["missing"]); used = [n for n in c["cells"]["S4/C-4"][2]["u"] if n in miss]
            up = []
            for n in used:
                a = src(n)
                if a in pos[s] and VD[s, "C-4", f].get(a) == V and VD[s, arm, f].get(a) != V and (s, arm, f, a) in CELL:
                    up.append(judge(s, arm, f, a, "loss", memo))
                else:
                    up.append(None)
            if used and all(u is not None for u in up):
                r["chain"] = [u["id"] for u in up]; cs = {u["cause"] for u in up}
                r["cause"] = cs.pop() if len(cs) == 1 else "undetermined"
            r["missing used"] = used
        return r
    memo = {}

    def against(arm):
        res = {"losses": [], "new wrong": [], "gains": []}
        for s in streams:
            for f in JUDGED:
                for i, v4 in VD[s, "C-4", f].items():
                    v = VD[s, arm, f][i]
                    if v4 == V and v != V: res["losses"].append(judge(s, arm, f, i, "loss", memo))
                    if v == W and v4 != W: res["new wrong"].append(judge(s, arm, f, i, "wrong", memo))
                    if v == V and v4 != V:
                        c = CELL[s, arm, f, i]; pt = {n: "".join({V: "Y", W: "W", U: "-", X: "?"}[verdict(x["p"], truth[s][i])] for x in xs) for n, xs in c["cells"].items()}
                        res["gains"].append({"stream": s, "id": i, "factor": f, "stable": pt["SX/arm"] == "YYYYY" and pt["S4/C-4"] == "-----", "patterns": pt})
        bad = res["losses"] + res["new wrong"]
        res["stable losses"] = sum(r["stable"] for r in res["losses"]); res["stable new wrong"] = sum(r["stable"] for r in res["new wrong"])
        res["stable by cause"] = dict(collections.Counter(r["cause"] for r in bad if r["stable"]))
        return res
    A = {a: against(a) for a in ("C-5", "C-4S", "C-5S")}
    out["against C-4"] = A
    s5 = A["C-5S"]
    out["P4a"] = {"met": not any(r["stable"] and r["cause"] != "capacity" for r in s5["losses"] + s5["new wrong"]), "stable by cause": s5["stable by cause"]}
    out["P4b"] = {"met": s5["stable losses"] == 0 and s5["stable new wrong"] == 0, "stable losses": s5["stable losses"], "stable new wrong": s5["stable new wrong"]}
    n4 = {f: sum(len(ok(s, "C-4", f)) for s in streams) for f in JUDGED}
    out["P4b"]["solved by C-4"] = n4; out["P4b"]["95% upper bound of the loss rate if 0 lost"] = {f: round(1 - 0.05 ** (1 / n), 5) for f, n in n4.items() if n}

    # ---- P5: does the recovery come from the tables kept by separation?
    def derived(s, f, i, seen):
        if i in seen: return False
        seen.add(i)
        t = T[s, "C-5S", f][i]
        if VD[s, "C-5S", f][i] != V: return False
        if any(n[0] == "X" for n in t["u"]): return True
        p = R[s, "C-5S", f]["probes"][pos[s][i]].get("without kept")
        if p is not None and verdict(p["p"], truth[s][i]) != V: return True
        for n in t["u"]:
            a = src(n)
            if a in pos[s] and VD[s, "C-4", f][a] == V and VD[s, "C-5", f][a] != V and derived(s, f, a, seen): return True
        return False
    rec = []
    for r in A["C-5"]["losses"]:
        if r["stable"] and VD[r["stream"], "C-5S", r["factor"]][r["id"]] == V:
            rec.append({"stream": r["stream"], "id": r["id"], "factor": r["factor"], "cause in C-5": r["cause"], "from kept tables": derived(r["stream"], r["factor"], r["id"], set())})
    groups = sorted({str(group(x["stream"])) for x in rec if x["from kept tables"]})
    out["P5"] = {"met": len(groups) >= 2, "groups": groups, "recovered": rec, "stable losses of C-5": A["C-5"]["stable losses"]}

    # ---- P6
    r6 = {f: round(sum(work(s, "C-4S", f) for s in streams) / sum(work(s, "C-4", f) for s in streams), 5) for f in JUDGED}
    out["P6"] = {"met": A["C-4S"]["stable losses"] == 0 and A["C-4S"]["stable new wrong"] == 0 and all(v <= 1.01 for v in r6.values()),
                 "stable losses": A["C-4S"]["stable losses"], "stable new wrong": A["C-4S"]["stable new wrong"], "work vs C-4": r6}

    # ---- growth: KEEP against RESET
    G = {}
    for f in FS:
        for g in sorted({group(s) for s in streams}, key=str):
            row = {}
            for a in ("C-4", "C-5", "C-5S"):
                kp = sum(len(ok(s, a, f) - ok(s, KEEP_OF[a], f)) for s in streams if group(s) == g); km = sum(len(ok(s, KEEP_OF[a], f) - ok(s, a, f)) for s in streams if group(s) == g)
                row[a] = [kp, km]
            g4, gS = row["C-4"][0] - row["C-4"][1], row["C-5S"][0] - row["C-5S"][1]
            row["verdict"] = "undecided: nothing to preserve" if g4 <= 0 else "preserved" if gS >= g4 else "not preserved"
            G[f"x{f:g} group {g}"] = row
    out["growth by group"] = G
    gr = {}
    for a in ("C-4", "C-5", "C-5S"):
        for f in FS:
            q = [[0, 0] for _ in range(4)]; kp = km = 0
            for s in streams:
                x, y = R[s, a, f]["tasks"], R[s, KEEP_OF[a], f]["tasks"]; n = len(x)
                kp += len(ok(s, a, f) - ok(s, KEEP_OF[a], f)); km += len(ok(s, KEEP_OF[a], f) - ok(s, a, f))
                for i, (t, u) in enumerate(zip(x, y)):
                    q[min(3, 4 * i // n)][0] += t["a"]; q[min(3, 4 * i // n)][1] += u["a"]
            gr[f"{a} x{f:g}"] = {"only with knowledge": kp, "only without": km, "work with / without": round(sum(z[0] for z in q) / sum(z[1] for z in q), 4), "by quarter of the stream": [round(z[0] / z[1], 3) for z in q]}
    out["growth"] = gr

    # ---- causal record: kept -> offered -> search cost -> later solving
    C = {}
    for a in ("C-4", "C-5", "C-4S", "C-5S"):
        for f in FS:
            it = [x for s in streams for x in R[s, a, f]["items"]]; ts = [t for s in streams for t in R[s, a, f]["tasks"]]
            kinds = collections.Counter(x["kind"] for x in it); w = sum(t["a"] for t in ts)
            C[f"{a} x{f:g}"] = {"kept": dict(kinds), "table entries kept": sum(x["entries"] for x in it), "bytes kept": sum(x["bytes"] for x in it),
                                "ever offered to a search": sum(x["supplied"] > 0 for x in it), "ever used": sum(bool(x["used_by"]) for x in it), "used twice": sum(x["promoted"] for x in it),
                                "mean active": round(sum(t["act"] for t in ts) / len(ts), 2), "mean offered": round(sum(t["sup"] for t in ts) / len(ts), 2),
                                "share of work opened by knowledge": round(sum(t["k"] for t in ts) / w, 4), "share of work by items the answer used": round(sum(t["ua"] for t in ts) / w, 4),
                                "work on items never used": round(sum(x["apps"] for x in it if not x["used_by"]) / w, 4),
                                "answers using knowledge": sum(bool(t["u"]) for t in ts), "work of unsolved or wrong tasks": round(sum(t["a"] for s in streams for t in R[s, a, f]["tasks"] if VD[s, a, f][t["id"]] != V) / w, 4),
                                "knowledge evaluation": sum(v[1] for s in streams for v in R[s, a, f]["totals"]["knowledge_evaluation"].values()),
                                "prediction work": sum(R[s, a, f]["totals"]["applications"] - R[s, a, f]["totals"]["task_applications"] for s in streams)}
    out["causal: kept, offered, cost"] = C
    dose = {}
    for a in ("C-4", "C-5S"):
        for f in (0.05, 1, 4):
            b = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
            for s in streams:
                for t, u in zip(R[s, a, f]["tasks"], R[s, KEEP_OF[a], f]["tasks"]):
                    n = t["act"]; k = "0" if n == 0 else "1-9" if n < 10 else "10-19" if n < 20 else "20-39" if n < 40 else "40+"
                    z = b[k]; z[0] += 1; z[1] += t["a"]; z[2] += u["a"]; z[3] += VD[s, a, f][t["id"]] == V and VD[s, KEEP_OF[a], f][t["id"]] != V; z[4] += VD[s, a, f][t["id"]] != V and VD[s, KEEP_OF[a], f][t["id"]] == V
            dose[f"{a} x{f:g}"] = {k: {"tasks": b[k][0], "work with / without": round(b[k][1] / b[k][2], 3), "only with": b[k][3], "only without": b[k][4]} for k in ("0", "1-9", "10-19", "20-39", "40+") if k in b}
    out["causal: by number of active items"] = dose
    kept = {}
    for f in JUDGED:
        z = collections.Counter(); ex = []
        for s in streams:
            for t, p in zip(R[s, "C-5S", f]["tasks"], R[s, "C-5S", f]["probes"]):
                if "without kept" in p:
                    q = p["without kept"]; v0, v1 = verdict(q["p"], truth[s][t["id"]]), VD[s, "C-5S", f][t["id"]]
                    z["tasks with a kept table active"] += 1; z["work with"] += t["a"]; z["work without"] += q["a"]
                    if v1 == V and v0 != V: ex.append((s, t["id"], "+"))
                    if v1 != V and v0 == V: ex.append((s, t["id"], "-"))
        kept[f"x{f:g}"] = {**z, "solved only with / only without": ex}
    out["causal: tables kept by separation"] = kept
    orc = {}
    for a in ("C-4", "C-5S"):
        z = collections.Counter()
        for s in streams:
            for t, p, u in zip(R[s, a, 1]["tasks"], R[s, a, 1]["probes"], R[s, KEEP_OF[a], 1]["tasks"]):
                tr = truth[s][t["id"]]; z["work, all active"] += t["a"]; z["solved, all active"] += VD[s, a, 1][t["id"]] == V
                q = p.get("only used")
                if q is None: z["work, only used"] += u["a"]; z["solved, only used"] += VD[s, KEEP_OF[a], 1][t["id"]] == V
                else:
                    z["work, only used"] += q["a"]; z["solved, only used"] += verdict(q["p"], tr) == V; z["tasks whose answer used knowledge"] += 1
                    z["their work, all active"] += t["a"]; z["their work, only used"] += q["a"]; z["their work, no knowledge"] += u["a"]; z["solved without knowledge among them"] += VD[s, KEEP_OF[a], 1][t["id"]] == V; z["solved among them"] += VD[s, a, 1][t["id"]] == V
        orc[a] = dict(z)
    out["causal: hindsight activation (x1)"] = orc

    hyp = "no" if not (out["P2"]["met"] and out["P3"]["met"] and out["P4a"]["met"]) else "yes" if out["P5"]["met"] else "undecided"
    out["hypothesis"] = hyp
    out["adoption (before CPU)"] = hyp == "yes" and out["P1"]["met"] and out["P4b"]["met"] and out["P6"]["met"]
    out["unknown"] = sum(1 for d in VD.values() for v in d.values() if v == X)
    out["files opened by the engine side"] = sorted({x for s in streams for x in data[s]["opened"]})
    dst = os.path.join(D, "pilot_judgment.json" if pilot else "judgment.json")
    json.dump(out, open(dst, "w"), indent=1, ensure_ascii=False)
    return out


if __name__ == "__main__":
    o = main("pilot" in sys.argv)
    for k in ("streams", "unknown", "files opened by the engine side"): print(k, o[k])
    for k, v in o["table"].items(): print(k, {a: b for a, b in v.items() if a != "solved by stream"})
    for k in ("P1", "P2", "P3", "P4a", "P4b", "P5", "P6"):
        print(k, {a: (b if not isinstance(b, list) or len(b) < 13 else f"{len(b)} entries") for a, b in o[k].items()})
    for a, r in o["against C-4"].items():
        print("==", a, "losses", len(r["losses"]), "stable", r["stable losses"], "| new wrong", len(r["new wrong"]), "stable", r["stable new wrong"], "| gains", len(r["gains"]), "stable", sum(x["stable"] for x in r["gains"]), "| stable by cause", r["stable by cause"])
        for x in r["losses"] + r["new wrong"]: print("   ", x["kind"], x["stream"], x["id"], f"x{x['factor']}", "stable" if x["stable"] else "boundary", x["cause"], x["chain"], x["patterns"], "added", x["added"], "missing", x["missing"])
    for k in ("growth by group", "growth", "causal: kept, offered, cost", "causal: by number of active items", "causal: tables kept by separation", "causal: hindsight activation (x1)"):
        print(k)
        for a, b in o[k].items(): print("   ", a, b)
    print("HYPOTHESIS", o["hypothesis"], "| ADOPTION before CPU", o["adoption (before CPU)"])
