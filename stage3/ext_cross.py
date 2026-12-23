"""Cross-check of two independent audits of the same external failures: this one (ext_audit.py: enumeration of the engine's language, up to 5 operations) and the design chat's
(results/L3/extfail/laws.json.gz: linear and polynomial recurrences over all listed OEIS terms). ABS evaluation problems missed without knowledge at 20 s. Reads recorded files only."""
import json, gzip, collections, os, sys
import ext_audit as X, ext_report as R
HERE = os.path.dirname(os.path.abspath(__file__))
def main(laws):
    mine = X.load("ABS"); theirs = json.load(gzip.open(laws)); d = R.verdicts()["ABS", "ABS 평가 (지식 없음)"]
    def law(a):
        l = theirs[a]
        return ("linear, order <=3" if l["cfin"][0] <= 3 else "linear, order >=4") if l["cfin"] else "polynomial coefficients" if l["prec"] else "neither"
    miss = [a for a in d if not d[a][0]]; c = collections.Counter((mine[a]["class"], law(a)) for a in miss); rows = []
    print("problems", len(d), "missed", len(miss))
    for k, n in sorted(c.items()): print(k[0].ljust(12), k[1].ljust(24), n)
    for a in miss:
        if mine[a]["class"] in ("budget", "longer"):
            L = [l for l in mine[a]["A"] if l.get("good_term")]; g = min(L, key=lambda l: l["good_min"]) if L else None
            rows.append([a, mine[a]["class"], law(a), theirs[a]["cfin"] and theirs[a]["cfin"][0], theirs[a]["N"][:80], g and [g["layer"], g["good_min"], g["good_term"]]])
    for r in rows: print(json.dumps(r, ensure_ascii=False))
    json.dump({"missed": len(miss), "table": {" | ".join(k): n for k, n in sorted(c.items())}, "in the language by this audit": rows}, open(HERE + "/results/L3/ext/cross.json", "w"), ensure_ascii=False, indent=1)
if __name__ == "__main__": main(sys.argv[1] if len(sys.argv) > 1 else HERE + "/results/L3/extfail/laws.json.gz")
