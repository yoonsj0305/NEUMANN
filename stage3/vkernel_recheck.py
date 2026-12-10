"""SR1 point 2: re-check every earlier kernel certificate with the corrected kernel. Originals are not modified; the
re-check goes to results/LOOP3/verify/kernel_recheck_sr1.json with old status, new status and per-class counts."""
import ast, glob, json, time
import vkernel as VK, loop3_suite as S

out = []
# (1) RI v3 dev1 base solutions (programs from the ISD tables)
old = {(c["domain_name"], c["family"]): c for c in json.load(open("results/LOOP3/verify/kernel_certificates_dev1.json"))}
for f in sorted(glob.glob("results/LOOP3/ri3_dev/ISD_*_s1.json")):
    d = json.load(open(f))
    for fam, v in d["solved"].items():
        o = old.get((d["domain"], fam))
        if o is None:
            continue
        spec = {"nat": (0, 5000), "list": (0, 6), "rel": (1, 3)}[d["domain"]]
        t0 = time.process_time()
        c = VK.certify(d["domain"], v["prog"], d["ops"], S.FAMILIES[d["domain"]][fam], spec)
        out.append({"set": "ri3_dev1_base", "domain": d["domain"], "family": fam, "old": o["status"],
                    "new": c["status"], "counts": c["counts"], "first": c["first"], "cpu": round(time.process_time() - t0, 2)})
# (2) cause-analysis programs (rec / reccond / branch / digital_root)
for o in json.load(open("results/LOOP3/verify/kernel_certificates_causes.json")):
    fam = o["family"]; dom = "list" if fam == "collapse_runs" else "nat"
    spec = (0, 8) if dom == "list" else (0, 100000)
    ref = S.FAMILIES[dom][fam]
    if o["prog"].startswith("cond("):          # the branch program was checked inline in the original script
        K = VK.Kernel("nat"); D, desc = VK.domain("nat", spec)
        a, b, pp, qq = ("half", "x"), ("inc", ("add", "x", ("dbl", "x"))), "x", ("dbl", ("half", "x"))
        c = VK.certify_core(D, desc, lambda x: K.ev(a, x) if K.ev(pp, x) == K.ev(qq, x) else K.ev(b, x), ref)
    else:
        c = VK.certify(dom, o["prog"], [], ref, spec)
    out.append({"set": "cause", "domain": dom, "family": fam, "old": o["status"], "new": c["status"],
                "counts": c["counts"], "first": c["first"]})
# (3) L3-SR0 dev accepted solutions
ev = json.load(open("results/L3/dev_evaluation.json"))
for row in ev["rows"]:
    if "kernel" not in row:
        continue
    d = json.load(open("results/L3/dev/" + row["file"]))
    dom, fam = d["domain"], d["family"]
    spec = {"nat": (0, 100000), "list": (0, 7), "rel": (1, 3)}[dom]
    c = VK.certify_m0(dom, ast.literal_eval(d["comb"]), d["fills_P"], d["fills_Q"], S.FAMILIES[dom][fam], spec)
    out.append({"set": "l3_sr0_dev", "file": row["file"], "domain": dom, "family": fam, "old": row["kernel"]["status"],
                "new": c["status"], "counts": c["counts"], "first": c["first"]})
json.dump({"kernel": VK._khash(), "rows": out}, open("results/LOOP3/verify/kernel_recheck_sr1.json", "w"), indent=1)
chg = [r for r in out if r["old"] != r["new"]]
print(len(out), "re-checked;", len(chg), "status changes")
for r in out:
    if r["old"] != r["new"] or r["counts"]["REF_ERROR"] or r["counts"]["CAND_FAIL"]:
        print(r["set"], r["domain"], r["family"], r["old"], "->", r["new"], r["counts"], r["first"])
