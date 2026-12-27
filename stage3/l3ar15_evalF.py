"""AR15 defect-fix evaluation: (1) random dependency chains (own seed "AR15-fix"): mismatches of kept entries after
ingest, one-level vs recursive; (2) paired F15 | F15OFF verdict changes, ingest actions, hypothesis labels;
(3) Q15 (quarantine) vs F15 on the lineage sets. Usage: python3 l3ar15_evalF.py"""
import json, random, collections
import loop3, l3s7_axiom as S7, l3ar_axiom as AR

loop3.set_dom("nat")
U = ["inc", "dec", "dbl", "half", "sq"]


def law(r):
    return {"form": "L2", "t": repr((r.choice(U), "x")), "size": 1}


def lc(op_id, sp, r):
    n = "lib:lib:" + op_id
    return {"form": "LC", "t": repr((r.choice(U), (n, "x"))), "size": 2, "ops": {n: sp}}


def ev(sp, xs):
    p = S7.predictor(sp)
    return [[x, p(x)] for x in xs]


def chain(r, i):
    """a base law, a dependency tree of depth 2-4 with branches, an error revision of the base, unrelated laws"""
    base = law(r)
    lib = [{"id": "b", "spec": base, "unit": {"evidence_points": ev(base, [0, 1])}}]
    nodes = [("b", base)]
    depth = r.randrange(2, 5)
    for d in range(1, depth + 1):
        for k in range(r.choice((1, 1, 2))):
            pid, psp = r.choice(nodes[-3:])
            sp = lc(pid, psp, r)
            xs = r.sample(range(0, 6), 2)
            nodes.append((f"n{d}_{k}", sp)); lib.append({"id": f"n{d}_{k}", "spec": sp, "unit": {"evidence_points": ev(sp, xs)}})
    rev = law(r)
    lib.append({"id": "b.rev", "spec": rev, "unit": {"revises": "lib:b", "revision_kind": "error", "evidence_points": ev(rev, [0, 1, 2])}})
    lib.append({"id": "u", "spec": law(r), "unit": {"evidence_points": [[1, 2]]}})
    return lib


def current(sp, versions):
    """the predictor rebuilt from the current version of every dependency (ground truth after a revision)"""
    M = {}
    for k in AR.refs(sp):
        if k in versions:
            M[k] = versions[k]
    return AR.rebuild(sp, M) if M else sp


def mismatches(lib, out):
    """kept entries whose spec still embeds a superseded or outdated dependency (any depth)"""
    ids = {e["id"]: e for e in out}
    bad = 0
    for e in out:
        R_ = AR.refs(e["spec"])
        if "b" in R_ and "b.rev" in ids:                 # still embeds the superseded law somewhere
            bad += 1; continue
        for k in R_:
            if k in ids and k != e["id"]:
                # the embedded copy of k must equal k's kept spec
                if not _embeds(e["spec"], k, ids[k]["spec"]):
                    bad += 1; break
    return bad


def _embeds(sp, k, ksp):
    if not isinstance(sp, dict):
        return True
    if sp.get("form") == "LC":
        for n, s2 in sp["ops"].items():
            if n.split(":")[-1] == k and s2 != ksp:
                return False
            if not _embeds(s2, k, ksp):
                return False
    if sp.get("form") == "C1":
        if sp.get("concept_family", "").split(":")[-1] == k and sp.get("concept") != ksp:
            return False
        return _embeds(sp.get("concept"), k, ksp)
    return True


res = {"chains": collections.Counter()}
r = random.Random("AR15-fix")
for i in range(64):
    lib = chain(r, i)
    AR.RIPPLE_RECURSIVE = False
    o1, l1 = AR.ingest(lib)
    AR.RIPPLE_RECURSIVE = True
    o2, l2 = AR.ingest(lib)
    AR.RIPPLE_RECURSIVE = False
    c = res["chains"]
    c["n"] += 1; c["entries"] += len(lib)
    c["mismatch_one_level"] += mismatches(lib, o1); c["mismatch_recursive"] += mismatches(lib, o2)
    c["chains_with_mismatch_one_level"] += mismatches(lib, o1) > 0; c["chains_with_mismatch_recursive"] += mismatches(lib, o2) > 0
    for a in l2:
        c["recursive_" + a[0]] += 1
res["chains"] = dict(res["chains"])

D = "results/L3/ar15/F/runs"
SETS = ["eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3"]
pair = collections.Counter(); changes = []; ing = collections.Counter(); hyp = collections.Counter()
for s in SETS:
    a = {(e["name"], e["generation"]): e for e in json.load(open(f"{D}/{s}_F15OFF.json"))}
    b = {(e["name"], e["generation"]): e for e in json.load(open(f"{D}/{s}_F15.json"))}
    for k in a:
        x, y = a[k], b.get(k)
        pair["n"] += 1
        pair["cert_OFF"] += x["verdict"] == "VERIFIED"; pair["cert_F15"] += y["verdict"] == "VERIFIED"
        pair["wrong_OFF"] += x["verdict"] == "WRONG"; pair["wrong_F15"] += y["verdict"] == "WRONG"
        if x["verdict"] != y["verdict"]:
            changes.append([s, k[0], k[1], x["verdict"], y["verdict"]])
            pair["lost_cert"] += x["verdict"] == "VERIFIED" and y["verdict"] != "VERIFIED"
            pair["extra_wrong"] += y["verdict"] == "WRONG" and x["verdict"] != "WRONG"
        for arm, e in (("OFF", x), ("F15", y)):
            for g in e.get("ingest") or []:
                ing[(arm, g[0])] += 1
        st = str(y.get("status") or "")
        hyp["unknown_status_F15"] += st.startswith("UNKNOWN")
    for e in b.values():
        hyp["library_out_F15"] += e.get("library_out") or 0
q = collections.Counter(); qchanges = []
for s in ("S1", "S2", "S3"):
    a = {(e["name"], e["generation"]): e for e in json.load(open(f"{D}/{s}_F15.json"))}
    b = {(e["name"], e["generation"]): e for e in json.load(open(f"{D}/{s}_Q15.json"))}
    for k in a:
        x, y = a[k], b[k]
        q["n"] += 1; q["cert_F15"] += x["verdict"] == "VERIFIED"; q["cert_Q15"] += y["verdict"] == "VERIFIED"
        q["wrong_F15"] += x["verdict"] == "WRONG"; q["wrong_Q15"] += y["verdict"] == "WRONG"
        q["lib_in_F15"] += x.get("library_in") or 0; q["lib_in_Q15"] += y.get("library_in") or 0
        if x["verdict"] != y["verdict"]:
            qchanges.append([s, k[0], k[1], x["verdict"], y["verdict"]])
res.update(pair=dict(pair), changes=changes, ingest={f"{a}:{b}": v for (a, b), v in ing.items()}, hypothesis=dict(hyp),
           quarantine=dict(q), quarantine_changes=qchanges)
json.dump(res, open("results/L3/ar15/F/summary.json", "w"), indent=1)
print(json.dumps(res, indent=1)[:4000])
