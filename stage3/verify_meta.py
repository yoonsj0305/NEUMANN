"""Independent check of metacognitive verdicts (2026-12-05).

For every IMPOSSIBLE verdict in a DISC result file, regenerate the task's training data from its generator (not from
the engine) and confirm that the certificate's input occurs with both certificate outputs, i.e. that no deterministic
function of the input fits the data. Also lists every UNKNOWN with its cause, and every IMPOSSIBLE on a task that some
result file solved (that would be a false impossibility).
usage: python verify_meta.py out.json result1.json [result2.json ...]
"""
import sys
import json
sys.argv, files = sys.argv[:1], sys.argv[1:]
out_path, files = files[0], files[1:]
import chain2 as C
import indep

C.VOC = C.setup()
seen_specs = set()
solved_any, verdicts = set(), []
for f in files:
    r = json.load(open(f))
    for spec, names in r.get("phases", []):
        if spec in seen_specs:
            continue
        seen_specs.add(spec)
        fam = (indep.make_rep(spec[4:]) if spec.startswith("rep:") else indep.make_fsm(spec[4:]) if spec.startswith("fsm:")
               else indep.make_noise(spec[6:]) if spec.startswith("noise:") else indep.make(spec[4:] if spec.startswith("ind:") else spec))
        C.TASKS.update(fam[0])
    solved_any |= set(r["solved"])
    for n, st in r.get("disc_status", {}).items():
        verdicts.append((f, n, st))
res = {"impossible": [], "unknown": [], "false_impossible": []}
for f, n, st in verdicts:
    if st.get("status") == "IMPOSSIBLE":
        cert = st["certificate"]
        td = C.ChainTask(n, n_fit=3000, n_sel=50)          # same generator, same seed as the run
        p = tuple(cert["input"])
        outs = {tuple(y) for q, y in td.fit_s if tuple(q) == p}
        ok = all(tuple(o) in outs for o in cert["outputs"]) and len({tuple(o) for o in cert["outputs"]}) == 2
        res["impossible"].append({"file": f, "task": n, "certificate_checked": ok, "outputs_seen": len(outs)})
        if n in solved_any:
            res["false_impossible"].append({"file": f, "task": n})
    elif st.get("status") == "UNKNOWN":
        res["unknown"].append({"file": f, "task": n, "cause": st.get("cause")})
res["summary"] = {"impossible": len(res["impossible"]),
                  "certificates_checked": sum(v["certificate_checked"] for v in res["impossible"]),
                  "false_impossible": len(res["false_impossible"]),
                  "unknown": len(res["unknown"]),
                  "unknown_without_cause": sum(1 for v in res["unknown"] if not v["cause"])}
json.dump(res, open(out_path, "w"), indent=1)
print(json.dumps(res["summary"]))
