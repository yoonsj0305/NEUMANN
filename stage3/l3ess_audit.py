"""ESSENCE audit (stage3/ESSENCE.md, prediction 1): classify the OEIS53/OEIS54 answers already recorded by which
intermediate quantity they read, and the unsolved sequences by what OEIS itself says defines them. Reads rows only."""
import json, re, collections, os, sys
SEQ = "/tmp/oeischk/oeisdata/seq"
SELFQ = {"L3", "L4r", "REC", "SELF"}          # read the task's own table at another input
CONSTQ = {"K2", "K4"}                          # read a discovered constant
NUMTH = re.compile(r"prime|divisor|sigma|phi\(|totient|partition|digit|binomial|factorial|fibonacci|catalan|squarefree|"
                   r"composite|gcd|lcm|mod |modulo|base |binary|decimal|continued fraction|sum of|number of", re.I)


def meta(aid):
    txt = open(os.path.join(SEQ, aid[:4], aid + ".seq")).read()
    F = " ".join(re.findall(r"^%F \S+ (.*)$", txt, re.M))
    N = (re.findall(r"^%N \S+ (.*)$", txt, re.M) or [""])[0]
    rec = bool(re.search(r"a\(n\s*-\s*\d\)", F))
    return {"name": N[:90], "recurrence_in_F": rec, "vocab_beyond_base": bool(NUMTH.search(N))}


def load():
    resc = json.load(open("results/L3/ar53/rescore_oeis.json"))
    sets = {}
    rows53 = {a: {e["name"]: e for e in json.load(open(p))} for a, p in
              (("C29R", "results/L3/ar53/runs/OEIS53_C29R.json"), ("STD", "results/L3/ar53/runs_fix/OEIS53_STD.json"),
               ("M54S", "results/L3/ar54/dev4/OEIS53_M54S.json"))}
    ver53 = {"C29R": resc["results/L3/ar53/runs/OEIS53_C29R.json"], "STD": resc["results/L3/ar53/runs_fix/OEIS53_STD.json"],
             "M54S": resc["results/L3/ar54/dev4/OEIS53_M54S.json"]}
    sets["OEIS53"] = (rows53, ver53)
    rows54 = {a: {e["name"]: e for e in json.load(open(f"results/L3/ar54/runs/OEIS54_{a}.json"))} for a in ("C29R", "STD", "M54S")}
    ver54 = {a: {n: e["verdict"] for n, e in R.items()} for a, R in rows54.items()}
    sets["OEIS54"] = (rows54, ver54)
    return sets


def form(a, e):
    if a == "STD":
        return ("closed", e.get("size")) if e.get("term") else (None, None)
    sp = e.get("spec") or {}
    f = sp.get("form")
    if f == "M54":
        return ("closed" if "z" not in sp["t"] else "law", sp.get("size"))
    return (f, sp.get("size"))


def main():
    out = {}
    for s, (rows, ver) in load().items():
        tab = []
        for n in sorted(rows["C29R"]):
            aid = n.split("-")[1]
            r = {"id": aid, **meta(aid)}
            for a in ("C29R", "STD", "M54S"):
                r[a] = ver[a][n]; r[a + "_form"] = form(a, rows[a][n])
            tab.append(r)
        V = lambda r, a: r[a] == "VERIFIED"
        c_only = [r for r in tab if V(r, "C29R") and not V(r, "STD")]
        s_only = [r for r in tab if V(r, "STD") and not V(r, "C29R")]
        none = [r for r in tab if not any(V(r, a) for a in ("C29R", "STD", "M54S"))]
        solved_any = [r for r in tab if any(V(r, a) for a in ("C29R", "STD", "M54S"))]
        cls = lambda r: "recurrence" if r["recurrence_in_F"] else ("vocabulary" if r["vocab_beyond_base"] else "closed/other")
        out[s] = {
            "n": len(tab),
            "P1a_C29R_only": [(r["id"], r["C29R_form"][0], r["name"][:50]) for r in c_only],
            "P1a_holds": sum(1 for r in c_only if r["C29R_form"][0] in SELFQ | CONSTQ), "P1a_n": len(c_only),
            "P1b_STD_only": [(r["id"], r["STD_form"][1], r["name"][:50]) for r in s_only],
            "P1b_holds": sum(1 for r in s_only if (r["STD_form"][1] or 0) > 4), "P1b_n": len(s_only),
            "C29R_verified_forms": dict(collections.Counter(r["C29R_form"][0] for r in tab if V(r, "C29R"))),
            "M54S_verified_forms": dict(collections.Counter(r["M54S_form"][0] for r in tab if V(r, "M54S"))),
            "unsolved_by_all": len(none), "unsolved_class": dict(collections.Counter(cls(r) for r in none)),
            "solved_class": dict(collections.Counter(cls(r) for r in solved_any)),
            "wrong": {a: [(r["id"], r[a + "_form"][0], r["name"][:40]) for r in tab if r[a] == "WRONG"] for a in ("C29R", "STD", "M54S")},
            "table": tab}
    json.dump(out, open("results/L3/essence_audit.json", "w"), indent=1, default=str)
    for s, o in out.items():
        print(s, {k: v for k, v in o.items() if k != "table"})


main()
