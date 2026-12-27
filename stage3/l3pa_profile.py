"""Phase A measurement (read-only on the frozen AR58 engine l3p1; development data only: AR58 REL tasks 0-11).
Measures: where CPU goes, re-enumeration of an already-built leaf bank, CPU spent after the first sufficient structure,
and run-to-run determinism of verdicts under CPU-time budgets. Output: results/L3/phaseA/profile.json"""
import json, cProfile, pstats, io, collections, hashlib, time, os
import l3p1 as P, l3f55
OUT = "results/L3/phaseA"
st = json.load(open("results/L3/ar58/streams.json"))
json.dump({"PROF": st["REL"][:12]}, open("/tmp/streams.json", "w")); P.OUT = "/tmp"
res = {}
orig_enum, orig_direct, orig_solve = l3f55.enum_first, P.direct, P.solve
bank, bank_cpu, task = collections.Counter(), collections.Counter(), {}
def enum_w(leaves, ys, t_end, *a, **k):
    key = hashlib.md5(repr(sorted(leaves.items())).encode()).hexdigest()
    t0 = time.process_time(); r = orig_enum(leaves, ys, t_end, *a, **k)
    bank[key] += 1; bank_cpu[key] += time.process_time() - t0
    return r
def direct_w(*a, **k):
    r = orig_direct(*a, **k)
    if r is not None and "t0" in task and task.get("first") is None:
        task["first"] = time.process_time() - task["t0"]
    return r
def solve_w(tab, lib, cids, depth, arm, t_end, formed):
    if depth == 0:
        task.clear(); task["t0"] = time.process_time(); task["first"] = None
    r = orig_solve(tab, lib, cids, depth, arm, t_end, formed)
    if depth == 0:
        res.setdefault("after_first", []).append({"first": task["first"], "total": round(time.process_time() - task["t0"], 3), "found": r is not None})
    return r
l3f55.enum_first = enum_w; P.enum_first = enum_w; P.direct = direct_w; P.solve = solve_w
pr = cProfile.Profile(); pr.enable(); P.run("PROF", "ML", "/tmp/pa1"); pr.disable()
tot = sum(bank_cpu.values())
res["enum_calls"], res["distinct_leaf_banks"], res["enum_cpu"] = sum(bank.values()), len(bank), round(tot, 2)
res["rebuild_cpu"] = round(sum(bank_cpu[k] * (bank[k] - 1) / bank[k] for k in bank if bank[k] > 1), 2)
s = pstats.Stats(pr); byfn = {f"{os.path.basename(k[0])}:{k[2]}": round(v[2], 2) for k, v in s.stats.items()}
res["profile_tottime_top"] = dict(sorted(byfn.items(), key=lambda kv: -kv[1])[:12]); res["profile_total"] = round(s.total_tt, 2)
ff = [x for x in res["after_first"] if x["found"] and x["first"] is not None]
res["solved_cpu_total"] = round(sum(x["total"] for x in ff), 2); res["solved_cpu_until_first_structure"] = round(sum(x["first"] for x in ff), 2)
# determinism: same code, same tasks, twice without profiler
l3f55.enum_first = orig_enum; P.enum_first = orig_enum; P.direct = orig_direct; P.solve = orig_solve
v = []
for rep in range(2):
    P.run("PROF", "ML", f"/tmp/pa_det{rep}")
    v.append([(r["id"], r["verdict"]) for r in json.load(open(f"/tmp/pa_det{rep}/PROF_ML.json"))["rows"]])
prof_v = [(r["id"], r["verdict"]) for r in json.load(open("/tmp/pa1/PROF_ML.json"))["rows"]]
res["verdicts"] = {"profiled": prof_v, "plain_1": v[0], "plain_2": v[1]}
res["verdict_flips"] = sorted({a[0] for a, b, c in zip(prof_v, v[0], v[1]) if len({a[1], b[1], c[1]}) > 1})
json.dump(res, open(f"{OUT}/profile.json", "w"), indent=1)
print({k: res[k] for k in ("enum_calls", "distinct_leaf_banks", "enum_cpu", "rebuild_cpu", "profile_total", "solved_cpu_total", "solved_cpu_until_first_structure", "verdict_flips")})
print(res["profile_tottime_top"])
