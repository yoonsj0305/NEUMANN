"""Phase C judge side (never imported by the engine). prepare: write the fit-only view the engine may read
(results/L3/phaseC/fit_streams.json: id, offset, 16 fit terms, judged indices). judge: verdicts from predictions.
A task is VERIFIED iff its predictions cover every judged index and all equal the hidden terms; WRONG if a structure
was produced otherwise; UNSOLVED if none. Usage: python3 l3pc_judge.py prepare | <comparison.json> (prints summary)"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "results/L3/ar58/streams.json")
FIT = os.path.join(HERE, "results/L3/phaseC/fit_streams.json")


def prepare():
    d = json.load(open(SRC))
    view = {s: [{"id": o["id"], "offset": o["offset"], "fit": o["terms"][:16], "judged_idx": [o["offset"] + j for j in range(16, 30)]}
                for o in d[s]] for s in ("REL", "REV", "UNREL")}
    json.dump(view, open(FIT, "w"))
    print("fit view written", {s: len(v) for s, v in view.items()})


def verdicts(comp):
    d = json.load(open(SRC))[comp["stream"]]
    truth = {o["id"]: {o["offset"] + j: o["terms"][j] for j in range(16, 30)} for o in d}
    out = {}
    for t in comp["tasks"]:
        if t.get("unknown"):
            out[t["id"]] = "UNKNOWN"; continue
        if t["struct"] is None:
            out[t["id"]] = "UNSOLVED"; continue
        p = {n: v for n, v in t["predictions"]}
        tr = truth[t["id"]]
        out[t["id"]] = "VERIFIED" if all(n in p and p[n] == y for n, y in tr.items()) else "WRONG"
    return out


if __name__ == "__main__":
    if sys.argv[1] == "prepare":
        prepare()
    else:
        v = verdicts(json.load(open(sys.argv[1])))
        print({k: sum(1 for x in v.values() if x == k) for k in ("VERIFIED", "WRONG", "UNSOLVED")})
