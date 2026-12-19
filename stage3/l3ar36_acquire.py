"""AR36 step 1: pre-registered replication of the AR35 acquisition with a new seed ("AR36") for rel, list, nat.
Usage: python3 l3ar36_acquire.py <out.json>"""
import json, sys, resource
resource.setrlimit(resource.RLIMIT_AS, (2500 * 2 ** 20, 2500 * 2 ** 20))
import l3invgen as G
out = {}
for d in ("rel", "list", "nat"):
    laws, log, cpu = G.acquire(d, seed="AR36")
    out[d] = {"cpu": cpu, "laws": {f"{k[0]}/{k[1]}": repr(v) for k, v in laws.items()}, "log": log}
    print(d, cpu, sorted(out[d]["laws"]), flush=True)
json.dump(out, open(sys.argv[1], "w"), indent=1, default=str)
