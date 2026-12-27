"""AR16 summaries: B (DERIVE vs ENUM/RANDQ/NOKQ), A (generations), R (cost-transfer replication). Usage: python3 l3ar16_eval.py B|A|R"""
import json, sys, collections


def rows(name):
    return [json.loads(l) for l in open(f"results/L3/ar16/{name}") if not json.loads(l)["key"].startswith("meta/")]


def meta(name):
    return {json.loads(l)["key"]: json.loads(l) for l in open(f"results/L3/ar16/{name}") if json.loads(l)["key"].startswith("meta/")}


def B():
    R = rows("B_rows.jsonl"); M = meta("B_rows.jsonl")
    out = {}
    for kind in ("NAT-HOM", "NAT-NON", "LIST-HOM", "LIST-ANTI", "LIST-NON"):
        for amb in ("low", "high"):
            S = [x for x in R if x["kind"] == kind and x["amb"] == amb]
            d = {"n": len(S)}
            for a in ("DERIVE", "ENUM", "RANDQ", "NOKQ"):
                d[a] = {"correct": sum(x[a]["correct"] for x in S), "wrong": sum(1 for x in S if x[a]["answered"] and not x[a]["correct"]),
                        "constructed": sum(x[a].get("constructed", False) for x in S),
                        "constructed_wrong": sum(1 for x in S if x[a].get("constructed") and not x[a]["correct"]),
                        "cpu_construct": round(sum(x[a]["cpu"] for x in S), 3)}
            d["DERIVE"]["queries"] = sum(x["DERIVE"]["queries"] for x in S)
            d["DERIVE"]["assignments"] = sum(x["DERIVE"].get("assignments", 0) for x in S)
            d["ENUM"]["value_evals"] = sum(x["ENUM"]["value_evals"] for x in S)
            out[f"{kind}/{amb}"] = d
    tot = {a: {k: sum(v[a][k] for v in out.values()) for k in ("correct", "wrong", "constructed", "constructed_wrong", "cpu_construct")}
           for a in ("DERIVE", "ENUM", "RANDQ", "NOKQ")}
    by_dom = {dom: {a: round(sum(v[a]["cpu_construct"] for k, v in out.items() if k.startswith(dom.upper())), 3) for a in ("DERIVE", "ENUM")}
              for dom in ("nat", "list")}
    hh = {a: sum(out[f"{k}/high"][a]["correct"] for k in ("NAT-HOM", "LIST-HOM", "LIST-ANTI")) for a in ("DERIVE", "ENUM", "RANDQ", "NOKQ")}
    res = {"table": out, "total": tot, "cpu_by_domain": by_dom, "high_HOM_ANTI_correct": hh, "meta": M}
    json.dump(res, open("results/L3/ar16/B_summary.json", "w"), indent=1, default=str)
    for k, d in out.items():
        print(k.ljust(15), " ".join(f"{a}:{d[a]['correct']}/{d[a]['wrong']}w(k{d[a]['constructed']},kw{d[a]['constructed_wrong']})" for a in ("DERIVE", "ENUM", "RANDQ", "NOKQ")),
              "q", d["DERIVE"]["queries"], "asg", d["DERIVE"]["assignments"], "ENUMevals", d["ENUM"]["value_evals"])
    print("TOTAL", tot); print("cpu", by_dom); print("high HOM+ANTI", hh)
    print({k: (v.get("dec_cpu"), v.get("src_cpu"), v.get("decs")) for k, v in M.items()})


def Rr():
    R = rows("R_rows.jsonl"); M = meta("R_rows.jsonl")
    out = {}
    for dom in ("nat", "list"):
        S = [x for x in R if x["dom"] == dom]
        out[dom] = {a: {"correct": sum(x[a]["correct"] for x in S), "wrong": sum(1 for x in S if x[a]["answered"] and not x[a]["correct"]),
                        "constructed": sum(x[a].get("constructed", False) for x in S), "cpu": round(sum(x[a]["cpu"] for x in S), 2)}
                    for a in ("NOK", "AUTO", "TONLY")}
        out[dom]["n"] = len(S)
    src = next(iter(M.values()))["src_cpu"]
    tot = {a: {k: sum(out[d][a][k] for d in out) for k in ("correct", "wrong", "constructed", "cpu")} for a in ("NOK", "AUTO", "TONLY")}
    tot["AUTO"]["lifecycle_cpu"] = round(tot["AUTO"]["cpu"] + src, 2)
    res = {"by_domain": out, "total": tot, "src_cpu": src, "ratio_TONLY_over_AUTO_lifecycle": round(tot["TONLY"]["cpu"] / tot["AUTO"]["lifecycle_cpu"], 3)}
    json.dump(res, open("results/L3/ar16/R_summary.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


def A():
    R = rows("A_rows.jsonl")
    out = {}
    for arm in ("NOMEM", "MEM", "MEM-SRC0", "SRC0-NOMEM", "CORRUPT-REV", "CORRUPT-NOREV"):
        S = [x for x in R if x["arm"] == arm]
        d = {}
        for gs, G in (("G1", (1,)), ("G2-4", (2, 3, 4))):
            T = [x for x in S if x["gen"] in G]
            d[gs] = {"n": len(T), "correct": sum(x["correct"] for x in T), "wrong": sum(1 for x in T if x["answered"] and not x["correct"]),
                     "constructed": sum(x["constructed"] for x in T), "constructed_wrong": sum(1 for x in T if x["constructed"] and not x["correct"]),
                     "from_corrupt": sum(1 for x in T if x.get("from_corrupt")), "from_corrupt_wrong": sum(1 for x in T if x.get("from_corrupt") and not x["correct"]),
                     "queries": sum(x["queries"] for x in T), "cpu_lifecycle": round(sum(x["cpu"] + x["ingest_cpu"] for x in T), 3),
                     "c_src": round(sum(x["c_src"] for x in T), 3), "c_dec": round(sum(x["c_dec"] for x in T), 4),
                     "c_rule": round(sum(x["c_rule"] for x in T), 4),
                     "events": collections.Counter(e[0] for x in T for e in x["events"]),
                     "ingest": collections.Counter(l[0] for x in T for l in x.get("ingest_log") or [])}
        out[arm] = d
    json.dump(out, open("results/L3/ar16/A_summary.json", "w"), indent=1, default=str)
    for arm, d in out.items():
        for g, v in d.items():
            print(arm.ljust(14), g, {k: v[k] for k in ("n", "correct", "wrong", "constructed", "constructed_wrong", "from_corrupt", "from_corrupt_wrong", "queries", "cpu_lifecycle", "c_src", "c_dec", "c_rule")}, dict(v["events"]), dict(v["ingest"]))


{"B": B, "R": Rr, "A": A}[sys.argv[1]]()
