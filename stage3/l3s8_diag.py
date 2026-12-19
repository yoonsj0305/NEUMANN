"""SR8 diagnosis (no learning change): peak memory and CPU of each stage-1 fitter, one per process, under the same
2 GiB RLIMIT. Usage: python3 l3s8_diag.py dom fam seed fitter [h]"""
import json, resource, sys, time
import loop2, loop3, l3s5_axiom as X, l3s6_axiom as Z, l3s7_axiom as S7
dom, fam, seed, fitter = sys.argv[1:5]
h = sys.argv[5] if len(sys.argv) > 5 else None
resource.setrlimit(resource.RLIMIT_AS, (2 * 2 ** 30, 2 * 2 ** 30))
loop3.set_dom(dom)
t0 = time.process_time()
obs = Z.ObsB(dom, fam, seed)
t_obs = time.process_time() - t0
rss_obs = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
t0 = time.process_time(); status = "ok"; found = None
try:
    if fitter == "L2": r = X.fit_L2(obs)
    elif fitter == "L4x": r = X.fit_L4x(obs)
    elif fitter == "L3": r = S7.fit_L3_h(obs, [h])
    elif fitter == "L4r": r = S7.fit_L4r_h(obs, [h])
    found = bool(r)
except MemoryError:
    status = "MemoryError"
print(json.dumps({"dom": dom, "fam": fam, "seed": seed, "fitter": fitter, "h": h, "status": status, "found": found,
                  "cpu": round(time.process_time() - t0, 2), "cpu_obs": round(t_obs, 2), "n_obs": len(obs.all),
                  "maxrss_mb_obs": rss_obs // 1024, "maxrss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024}))
