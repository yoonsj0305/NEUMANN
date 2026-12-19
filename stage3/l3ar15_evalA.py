"""AR15 P0-A summary over checkpoint rows. Usage: python3 l3ar15_evalA.py [suffix ...]  (e.g. '' _r2 _r2_fresh)"""
import json, sys, os
A = ["NOK", "SRC0", "AUTO", "TONLY", "HUMAN"]


def table(suffix):
    rows = []
    for dom in ("nat", "list"):
        p = f"results/L3/ar15/A/rows_{dom}{suffix}.jsonl"
        if os.path.exists(p):
            rows += [json.loads(l) for l in open(p)]
    out = {}
    for kind in ("NAT-HOM", "NAT-NON", "LIST-HOM", "LIST-ANTI", "LIST-NON"):
        for amb in ("low", "high"):
            S = [x for x in rows if x["kind"] == kind and x["amb"] == amb]
            if not S:
                continue
            d = {"n": len(S)}
            for a in A:
                d[a] = {"correct": sum(x[a]["correct"] for x in S),
                        "wrong": sum(1 for x in S if x[a]["answered"] and not x[a]["correct"]),
                        "constructed": sum(bool(x[a].get("constructed")) for x in S),
                        "constructed_wrong": sum(1 for x in S if x[a].get("constructed") and not x[a]["correct"]),
                        "cpu": round(sum(x[a]["cpu"] for x in S), 1)}
            d["RAND"] = {k: round(sum(x["RAND"][k] for x in S), 2) for k in ("correct", "wrong", "constructed_wrong")}
            d["AUTO_base_points"] = sorted({x["AUTO"]["info"].get("base_points") for x in S if x["AUTO"].get("constructed")})
            d["AUTO_why"] = {}
            for x in S:
                w = x["AUTO"]["info"]["why"]; d["AUTO_why"][w] = d["AUTO_why"].get(w, 0) + 1
            out[f"{kind}/{amb}"] = d
    tot = {a: {k: sum(v[a][k] for v in out.values()) for k in ("correct", "wrong", "constructed", "constructed_wrong", "cpu")} for a in A}
    tot["RAND"] = {k: round(sum(v["RAND"][k] for v in out.values()), 2) for k in ("correct", "wrong", "constructed_wrong")}
    return out, tot, len(rows)


if __name__ == "__main__":
    res = {}
    for suf in (sys.argv[1:] or [""]):
        suf = "" if suf == "-" else suf
        out, tot, n = table(suf)
        res[suf or "run1"] = {"rows": n, "table": out, "total": tot}
        print("==", suf or "run1", n)
        for k, d in out.items():
            print(k.ljust(15), " ".join(f"{a}:{d[a]['correct']}/{d[a]['wrong']}w(k{d[a]['constructed']},kw{d[a]['constructed_wrong']})" for a in A),
                  "RAND:%.2f/%.2fw" % (d["RAND"]["correct"], d["RAND"]["wrong"]), "bp", d["AUTO_base_points"])
        print("TOTAL", json.dumps(tot))
    json.dump(res, open("results/L3/ar15/A/summary.json", "w"), indent=1)
