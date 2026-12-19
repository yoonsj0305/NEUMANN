"""External supervisor: runs one job, records child CPU (user+sys) and peak RSS whatever the outcome."""
import json, resource, subprocess, sys, time
out = sys.argv[1]; cmd = sys.argv[2:]
t0 = time.time()
p = subprocess.run(cmd)
ru = resource.getrusage(resource.RUSAGE_CHILDREN)
json.dump({"cmd": cmd, "returncode": p.returncode, "cpu": round(ru.ru_utime + ru.ru_stime, 2),
           "maxrss_mb": round(ru.ru_maxrss / 1024), "wall": round(time.time() - t0, 1),
           "limit": "RLIMIT_AS 2 GiB (virtual address space), set inside the job"}, open(out, "w"), indent=1)
