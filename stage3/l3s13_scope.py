"""SR13 scope justification (evaluator-free, analytic): for nat laws without recursion (L2, K2, K4, L4x), prove by
interval arithmetic the largest input bound X (power of two) such that every intermediate value stays inside the
substrate's defined range (<= 10^15) for all x in [0, X]. This is a definedness scope, not a correctness proof."""
import json
import l3s5_axiom as X

BIG = 10 ** 15


def iv(t, lo, hi, r=None):
    if t in ("x", "u"):
        return lo, hi
    if t == "r":
        return r
    op, *args = t
    a = [iv(c, lo, hi, r) for c in args]
    if any(v is None for v in a):
        return None
    if op == "inc": out = (a[0][0] + 1, a[0][1] + 1)
    elif op == "dec": out = (max(0, a[0][0] - 1), max(0, a[0][1] - 1))
    elif op == "dbl": out = (2 * a[0][0], 2 * a[0][1])
    elif op == "half": out = (a[0][0] // 2, a[0][1] // 2)
    elif op == "sq": out = (a[0][0] ** 2, a[0][1] ** 2)
    elif op == "add": out = (a[0][0] + a[1][0], a[0][1] + a[1][1])
    elif op == "sub": out = (max(0, a[0][0] - a[1][1]), max(0, a[0][1] - a[1][0]))
    elif op == "mul": out = (a[0][0] * a[1][0], a[0][1] * a[1][1])
    elif op == "div": out = (0, a[0][1])
    elif op == "mod": out = (0, max(0, a[1][1] - 1))
    elif op == "max": out = (max(a[0][0], a[1][0]), max(a[0][1], a[1][1]))
    elif op == "min": out = (min(a[0][0], a[1][0]), min(a[0][1], a[1][1]))
    else:
        return None
    return out if out[1] <= BIG else None


def terms_of(spec):
    f = spec["form"]
    if f == "L2":
        return [X._lit(spec["t"])], None
    if f == "L4x":
        return [X._lit(spec[k]) for k in "abpq"], None
    if f in ("K2", "K4") and spec.get("c"):
        c = X._lit(spec["c"])
        keys = ["t"] if f == "K2" else list("abpq")
        return [X._lit(spec[k]) for k in keys], c
    return None, None


def scope(spec):
    ts, c = terms_of(spec)
    if ts is None:
        return None
    best = None
    for e in range(0, 64):
        Xb = 2 ** e
        rc = iv(c, 0, Xb) if c is not None else None
        if c is not None and rc is None:
            break
        if all(iv(t, 0, Xb, rc) is not None for t in ts):
            best = Xb
        else:
            break
    return best


if __name__ == "__main__":
    import loop3
    loop3.set_dom("nat")
    r = json.load(open("results/L3/sr12/runs_v2/D_nat.json"))["results"]
    out = {}
    for k, v in sorted(r.items()):
        if v["spec"] is None:
            continue
        s = scope(v["spec"])
        out[k] = {"form": v["spec"]["form"], "proven_defined_up_to": s}
    json.dump(out, open("results/L3/sr13_scope_nat.json", "w"), indent=1)
    from collections import Counter
    print(Counter("unbounded(>=2^63)" if (s := o["proven_defined_up_to"]) == 2 ** 63 else ("n/a (recursive or other)" if s is None else "bounded") for o in out.values()))
    for k, o in out.items():
        if o["proven_defined_up_to"] is not None and o["proven_defined_up_to"] < 2 ** 63 and k.endswith("dev1"):
            print(k, o)
