"""AR37: acquisition with the common form (l3invgen2), seed "AR37", rel / nat / list. Usage: python3 l3ar37_acquire.py <out>"""
import json, sys, resource
resource.setrlimit(resource.RLIMIT_AS, (2500 * 2 ** 20, 2500 * 2 ** 20))
import l3invgen2 as G2
out = {}
for d in ("rel", "nat", "list"):
    laws, log, cpu, ords = G2.acquire(d, seed="AR37")
    out[d] = {"cpu": cpu, "orders": ords, "laws": {f"{k[0]}/{k[1]}": repr(v) for k, v in laws.items()}, "log": log}
    print(d, cpu, ords, sorted(out[d]["laws"]), flush=True)
json.dump(out, open(sys.argv[1], "w"), indent=1, default=str)
