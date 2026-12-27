"""AR3 gates (contract results/L3/L3_AR3_CONTRACT.md with amendment 1).
Usage: python3 l3ar3_eval.py [steps|final]"""
import json, os, sys
from collections import Counter
import l3ar3_exact as EX

R1, R2, R3 = "results/L3/ar1/runs", "results/L3/ar2/runs", "results/L3/ar3"
G = f"{R3}/runsG"
PUB = ("eval1", "probe", "attention", "memory")
DEVS = ("E1", "E2")
ALL = PUB + DEVS


def rows(d, s, a):
    p = f"{d}/{s}_{a}.json"
    return json.load(open(p)) if os.path.exists(p) else None


def arm_rows(a, sets=ALL, d=G):
    return {s: rows(d, s, a) for s in sets if rows(d, s, a) is not None}


def summary(a, sets=ALL, d=G):
    out = {}
    for s, R in arm_rows(a, sets, d).items():
        c = Counter(r["verdict"] for r in R)
        out[s] = {"V": c["VERIFIED"], "W": c["WRONG"], "U": c["UNKNOWN"], "S": c["UNSOLVED"], "D": c["DEFECT"], "X": c["UNSUPPORTED"],
                  "cpu": round(sum(r["process_cpu"] or 0 for r in R), 1), "q": sum(r["queries"] for r in R),
                  "overrun": sum(1 for r in R if (r.get("rusage") or {}).get("signal") or (r["process_cpu"] or 0) > 25),
                  "budget_stops": sum(1 for r in R if r.get("cpu_budget_hit")),
                  "max_rss_mb": max([(r.get("rusage") or {}).get("maxrss_mb") or 0 for r in R]),
                  "q_by_phase": dict(sum((Counter(r.get("queries_by_phase") or {}) for r in R), Counter()))}
    tot = {k: sum(v[k] for v in out.values()) for k in ("V", "W", "U", "S", "D", "cpu", "q", "overrun", "budget_stops")}
    tot["cpu"] = round(tot["cpu"], 1)
    tot["cpu_public"] = round(sum(out[s]["cpu"] for s in PUB if s in out), 1)
    tot["max_rss_mb"] = max([v["max_rss_mb"] for v in out.values()] or [0])
    return {"sets": out, "total": tot}


def versus(a, base, sets=ALL, d=G):
    A, B = arm_rows(a, sets, d), arm_rows(base, sets, d)
    lost, wrong, gained = [], [], []
    for s in A:
        if s not in B:
            continue
        bv = {r["name"]: r["verdict"] for r in B[s]}
        for r in A[s]:
            v, b = r["verdict"], bv.get(r["name"])
            if b == "VERIFIED" and v != "VERIFIED":
                lost.append(f"{s}:{r['name']}:{v}")
            if v == "WRONG" and b != "WRONG":
                wrong.append(f"{s}:{r['name']}")
            if v == "VERIFIED" and b != "VERIFIED":
                gained.append(f"{s}:{r['name']}:{b}")
    ca = sum(r["process_cpu"] or 0 for R in A.values() for r in R)
    cb = sum(r["process_cpu"] or 0 for s, R in B.items() if s in A for r in R)
    return {"lost": lost, "extra_wrong": wrong, "gained": gained, "cpu": round(ca, 1), "cpu_base": round(cb, 1)}


def adopt(v):
    return not v["extra_wrong"] and not v["lost"] and (len(v["gained"]) > 0 or v["cpu"] < v["cpu_base"])


def evidence(a, sets=ALL, d=G):
    c = Counter()
    for R in arm_rows(a, sets, d).values():
        for r in R:
            e = r.get("evidence") or {}
            c[(r["verdict"], e.get("state"))] += 1
    return {f"{k[0]}|{k[1]}": n for k, n in sorted(c.items(), key=str)}


def revision_stats(a, sets=DEVS, d=G):
    out = {}
    for s, R in arm_rows(a, sets, d).items():
        revs = [(r["name"], r["revision"], r["verdict"], r["meta"].get("type")) for r in R if r.get("revision")]
        audit = sum(1 for r in R for _ in (r.get("audit") or []))
        rel = [(r["name"], r.get("relevance_review"), r["verdict"]) for r in R if r.get("relevance_review")]
        uses_rev = [(r["name"], r["verdict"], r["generation"]) for r in R
                    if r["verdict"] == "VERIFIED" and ('"rev:' in json.dumps(r.get("spec")) or '.rev"' in json.dumps(r.get("spec")))]
        v23 = sum(r["verdict"] == "VERIFIED" for r in R if r["generation"] >= 2)
        by_type = {t: dict(Counter(r["verdict"] for r in R if r["meta"].get("type") == t)) for t in ("wrong", "scope", "correct", "unneeded")}
        out[s] = {"revisions": revs, "audit_entries": audit, "relevance_reviews": rel, "verified_using_revised": uses_rev,
                  "verified_gen23": v23, "by_type": by_type}
    return out


def steps():
    out = {}
    out["b"] = {a: summary(a)["total"] for a in ("A0G", "B1G", "B2G")}
    for b in ("B1G", "B2G"):
        ex = EX.compare(G, list(ALL), "A0G", b)
        out["b"][b]["exact"] = {"same": ex["same"], "differ": ex["differ"], "budget_skipped": ex["budget_skipped"],
                                "input_differs": ex.get("input_differs", [])}
        out["b"][b]["gate_b"] = (not ex["differ"]) and out["b"][b]["cpu"] < out["b"]["A0G"]["cpu"]
    passing = [b for b in ("B1G", "B2G") if out["b"][b]["gate_b"]]
    base = min(passing, key=lambda b: out["b"][b]["cpu"]) if passing else "A0G"
    out["base"] = base
    out["note_base"] = "c/d/e arms were run on B2G options; valid as 'base + change' only if base == B2G"
    for a in ("CSG", "CXG", "DR2G", "DR4G", "DR8G", "DAG", "ETG"):
        if not arm_rows(a):
            continue
        v = versus(a, base)
        out[a] = {"total": summary(a)["total"], "vs_base": v, "adopt": adopt(v), "evidence": evidence(a)}
    out["e"] = {a: revision_stats(a) for a in ("ETG", "ETNOREVG", "ETMEMOFFG") if arm_rows(a, DEVS)}
    out["base_evidence"] = evidence(base)
    return out


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "steps"
    if what == "steps":
        res = steps()
        json.dump(res, open(f"{R3}/steps.json", "w"), indent=1, default=str)
        print(json.dumps(res, indent=1, default=str))


# ---------------------------------------------------------------- final gates (integrated candidate I)
IA = "DR4G"   # I = B2 base + reserve 4 = exactly the DR4G options on the same deployment (no separate rerun, rule 2)


def final():
    out = {"I_is": IA, "I": summary(IA), "evidence": evidence(IA)}
    lost, extra = [], []
    for s in PUB:
        F = {r["name"]: r for r in rows(G, s, IA)}
        A = {r["name"]: r["verdict"] for r in rows(R1, s, "FULL")}
        Z = {r["name"]: r["verdict"] for r in rows(R1, s, "FROZEN")}
        lost += [f"{s}:{n}:{F[n]['verdict']}" for n in F if (Z.get(n) == "VERIFIED" or A.get(n) == "VERIFIED") and F[n]["verdict"] != "VERIFIED"]
        extra += [f"{s}:{n}" for n in F if F[n]["verdict"] == "WRONG" and Z.get(n) != "WRONG"]
    import l3s15_judge as J
    base = {(r["domain"], r["family"], r["seed"]) for r in json.load(open("results/L3/sr8/evaluation.json")) if r["arm"] == "E" and r["outcome"] == "VERIFIED"}
    dev = {}
    for d in ("nat", "list", "rel"):
        p = f"{R3}/dev196/dev196_I_{d}.json"
        if os.path.exists(p):
            for k, r in json.load(open(p))["results"].items():
                f, sd = k.split("|")
                dev[(d, f, sd)] = (J.judge(d, f, sd, r["spec"]) if r["spec"] else ("UNKNOWN" if (r.get("status") or "").startswith("UNKNOWN") else "UNSOLVED"))
    Vd = {k for k, v in dev.items() if v == "VERIFIED"}
    dev16 = {}
    for d in ("nat", "list", "rel"):
        p = f"{R3}/dev196/dev196_I16_{d}.json"
        if os.path.exists(p):
            for k, r in json.load(open(p))["results"].items():
                f, sd = k.split("|")
                dev16[(d, f, sd)] = (J.judge(d, f, sd, r["spec"]) if r["spec"] else ("UNKNOWN" if (r.get("status") or "").startswith("UNKNOWN") else "UNSOLVED"))
    out["dev196_initial16_cap16"] = {"n": len(dev16), "outcomes": dict(Counter(dev16.values())),
                                     "eval1_frozen_reference": "EVAL1_PROTOCOL.md section 8: certified 149, wrong 4, unsolved 43"}
    out["G1"] = {"lost": lost, "extra_wrong": extra,
                 "dev196": {"n": len(dev), "verified": len(Vd), "base_kept": base <= Vd, "lost_base": sorted(map(list, base - Vd)),
                            "wrong": sum(v == "WRONG" for v in dev.values()), "outcomes": dict(Counter(dev.values()))}}
    out["G1"]["yes"] = not lost and not extra and len(dev) == 196 and base <= Vd and out["G1"]["dev196"]["wrong"] == 0
    # G2: the library a session gets = what the previous generation's sessions returned (same domain)
    viol = []
    for s in ALL:
        R = rows(G, s, IA)
        for g in sorted({r["generation"] for r in R}):
            prev = [r for r in R if r["generation"] == g - 1]
            for r in [r for r in R if r["generation"] == g]:
                expect = sum(p["library_out"] for p in prev if p["domain"] == r["domain"]) if g > 1 else 0
                if r["library_in"] != expect:
                    viol.append([s, r["name"], r["library_in"], expect])
    out["G2"] = {"violations": viol, "yes": not viol}
    rs = {a: revision_stats(a) for a in (IA, "INOREV", "IMEMOFF") if arm_rows(a, DEVS)}
    out["revision"] = rs
    g3 = {}
    for s in DEVS:
        I_ = rs.get(IA, {}).get(s, {})
        N_ = {r["name"]: r["verdict"] for r in (rows(G, s, "INOREV") or [])}
        solved = [t for t in I_.get("verified_using_revised", [])]
        causal = [t for t in solved if N_.get(t[0]) != "VERIFIED"]
        g3[s] = {"revisions": len(I_.get("revisions", [])), "verified_using_revised": solved, "lost_without_revision": causal}
    out["G3"] = g3
    out["G3"]["yes"] = sum(v["revisions"] for v in g3.values() if isinstance(v, dict)) >= 1 and \
        sum(len(v["lost_without_revision"]) for v in g3.values() if isinstance(v, dict)) >= 1
    viol = []
    for s in DEVS:
        for name, rev, verdict, typ in rs.get(IA, {}).get(s, {}).get("revisions", []):
            if typ in ("correct", "unneeded"):
                viol.append([s, name, "revision of a correct / unneeded memory", rev.get("kind")])
            if typ == "scope" and rev.get("kind") == "error":
                viol.append([s, name, "scope memory classified as error"])
    out["G4"] = {"violations": viol, "yes": not viol}
    t = out["I"]["total"]
    out["G5"] = {"overrun": t["overrun"], "defects": t["D"], "max_rss_mb": t["max_rss_mb"], "budget_stops": t["budget_stops"],
                 "yes": t["overrun"] == 0 and t["D"] == 0 and t["max_rss_mb"] <= 2048}
    ar1_pub = round(sum(r["process_cpu"] for s in PUB for r in rows(R1, s, "FULL")), 1)
    out["G6"] = {"cpu_public_I": t["cpu_public"], "cpu_public_AR1": ar1_pub, "yes": out["G1"]["yes"] and t["cpu_public"] <= ar1_pub}
    cmp_ = {}
    for name, (d, a) in {"FROZEN": (R1, "FROZEN"), "AR1": (R1, "FULL"), "AR2": (R2, "FULL2"), "STD": (G, "STDG"), "STDINC": (G, "STDINCG"),
                         "I": (G, IA)}.items():
        cmp_[name] = {}
        for s in ALL:
            dd, aa = d, a
            if s in DEVS and name in ("FROZEN", "AR1"):
                dd, aa = R2, ("FROZEN" if name == "FROZEN" else "AR1")
            R = rows(dd, s, aa)
            if R is None:
                continue
            c = Counter(r["verdict"] for r in R)
            cmp_[name][s] = {"V": c["VERIFIED"], "W": c["WRONG"], "U": c["UNKNOWN"], "S": c["UNSOLVED"], "D": c["DEFECT"],
                             "cpu": round(sum(r["process_cpu"] or 0 for r in R), 1), "q": sum(r["queries"] for r in R)}
    out["G7"] = cmp_
    out["answer_yes"] = all(out[g]["yes"] for g in ("G1", "G2", "G3", "G4", "G5", "G6"))
    return out


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "final":
    res = final()
    json.dump(res, open(f"{R3}/summary.json", "w"), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str))
