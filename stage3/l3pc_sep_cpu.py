"""Repeated real-CPU measurement of the separation contract: C-4 and C-5S only, nsub in CPU mode (20 s per task), the first 30
tasks of LINK1-5, three repeats. The two arms of a (stream, repeat) run back to back in one worker, in an order that
alternates, so that drift of the machine does not fall on one arm. Nothing else heavy may run at the same time.
  python3 l3pc_sep_cpu.py run      (2 workers; finished files are skipped, interrupted ones restart from the beginning)
  python3 l3pc_sep_cpu.py judge    per-repeat CPU, solved sets, every task whose results differ (no majority vote)"""
import collections, concurrent.futures as cf, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "results/L3/sep/cpu")
CFG, N, REP, STREAMS = {"C-4": "C2c", "C-5S": "C5S"}, 30, (1, 2, 3), ("LINK1", "LINK2", "LINK3", "LINK4", "LINK5")
name = lambda a, s, r: os.path.join(D, f"{a}_{s}_r{r}")


def unit(x):
    s, r = x; arms = ["C-4", "C-5S"] if (STREAMS.index(s) + r) % 2 == 0 else ["C-5S", "C-4"]
    for a in arms:
        p = name(a, s, r)
        if os.path.exists(p + ".json"):
            continue
        if os.path.exists(p + ".log"):
            k = 1
            while os.path.exists(f"{p}_interrupted{k}.log"): k += 1
            os.rename(p + ".log", f"{p}_interrupted{k}.log")
        with open(p + ".log", "w") as f:
            c = subprocess.run([sys.executable, "-m", "nsub.run", s, "ML", "cpu", CFG[a], p + ".json", str(N)], cwd=HERE, stdout=f, stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONHASHSEED="0"))
        print(s, r, a, "exit", c.returncode, flush=True)


def judge():
    truth = {s: {o["id"]: o["judged"] for o in v} for s, v in json.load(open(os.path.join(HERE, "results/L3/sep/sep_truth.json"))).items()}
    X = collections.defaultdict(dict); cpu = collections.defaultdict(float); rss = collections.defaultdict(float); tc = collections.defaultdict(list)
    for a in CFG:
        for r in REP:
            for s in STREAMS:
                d = json.load(open(name(a, s, r) + ".json")); cpu[a, r] += d["totals"]["process_cpu"]; rss[a] = max(rss[a], d["totals"]["maxrss_mb"])
                for t in d["tasks"]:
                    p = [v for _, v in t["predictions"]]
                    X[s, t["id"]][a, r] = "?" if t["unknown"] else "-" if t["struct"] is None else "Y" if p == truth[s][t["id"]] else "W"; tc[a, s, t["id"]].append(t["cpu"])
    row = {k: {a: "".join(v[a, r] for r in REP) for a in CFG} for k, v in X.items()}
    out = {"tasks": len(row), "process CPU by repeat": {a: [round(cpu[a, r], 1) for r in REP] for a in CFG}, "ratio by repeat": [round(cpu["C-5S", r] / cpu["C-4", r], 4) for r in REP],
           "ratio of totals": round(sum(cpu["C-5S", r] for r in REP) / sum(cpu["C-4", r] for r in REP), 4), "max RSS MB": dict(rss),
           "solved by repeat": {a: [sum(v[a][i] == "Y" for v in row.values()) for i in range(3)] for a in CFG}, "wrong by repeat": {a: [sum(v[a][i] == "W" for v in row.values()) for i in range(3)] for a in CFG},
           "unknown": sum(v[a].count("?") for v in row.values() for a in CFG),
           "tasks whose results differ in any repeat": {f"{s} {i}": v for (s, i), v in row.items() if len(set(v["C-4"] + v["C-5S"])) > 1},
           "C-4 3/3 but C-5S missed at least once": [f"{s} {i}" for (s, i), v in row.items() if v["C-4"] == "YYY" and v["C-5S"] != "YYY"],
           "stable loss (3/3 against 0/3)": [f"{s} {i}" for (s, i), v in row.items() if v["C-4"] == "YYY" and "Y" not in v["C-5S"]],
           "CPU of tasks solved by both in all repeats": {a: round(sum(sum(tc[a, s, i]) for (s, i), v in row.items() if v["C-4"] == v["C-5S"] == "YYY"), 1) for a in CFG}}
    json.dump(out, open(os.path.join(D, "cpu_judgment.json"), "w"), indent=1, ensure_ascii=False)
    for k, v in out.items(): print(k, v)


if __name__ == "__main__":
    os.makedirs(D, exist_ok=True)
    if sys.argv[1] == "run":
        with cf.ThreadPoolExecutor(2) as ex: list(ex.map(unit, [(s, r) for r in REP for s in STREAMS]))
        print("done", flush=True)
    else:
        judge()
