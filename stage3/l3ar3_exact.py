"""AR3 b exactness check: same spec, status, verdict and query trace for tasks where neither arm hit the CPU budget."""
import json, re, sys, os


def norm(x):
    """library ids are opaque per run (harness tid uses the per-process str hash): compare up to them"""
    return re.sub(r'"(lib|prem|rev):t\d+', '"\\1:*', json.dumps(x, sort_keys=True))


def load(d, s, a):
    p = f"{d}/{s}_{a}.json"
    return {r["name"]: r for r in json.load(open(p))} if os.path.exists(p) else None


def compare(d, sets, a, b):
    out = {"same": 0, "differ": [], "budget_skipped": 0}
    for s in sets:
        A, B = load(d, s, a), load(d, s, b)
        if A is None or B is None:
            continue
        for n in A:
            ra, rb = A[n], B[n]
            if ra.get("cpu_budget_hit") or rb.get("cpu_budget_hit"):
                out["budget_skipped"] += 1; continue
            if ra.get("library_in") != rb.get("library_in"):     # the input differs (library from an earlier generation whose task hit the budget in one arm)
                out.setdefault("input_differs", []).append([s, n, ra.get("library_in"), rb.get("library_in")]); continue
            ka = (norm(ra["spec"]), ra["status"], ra["verdict"], json.dumps(ra.get("trace")), norm(ra.get("hypothesis")))
            kb = (norm(rb["spec"]), rb["status"], rb["verdict"], json.dumps(rb.get("trace")), norm(rb.get("hypothesis")))
            if ka == kb:
                out["same"] += 1
            else:
                out["differ"].append([s, n, [i for i in range(5) if ka[i] != kb[i]]])
    return out


if __name__ == "__main__":
    d, a, b = sys.argv[1:4]
    print(json.dumps(compare(d, ["eval1", "probe", "attention", "memory", "E1", "E2"], a, b), indent=1))
