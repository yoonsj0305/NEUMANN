"""SR3: MDL compression of an acquired library into hierarchical units (contract L3_SR3_CONTRACT.md).
Candidates: every contiguous token run (at any nesting level) of every entry, hole-canonicalised. Greedy selection by
net description-length saving  count * (size - 1) - size  (> 0 required): a unit replaces each occurrence by one token
and costs its own size once. After each selection the entries are rewritten with a unit token; entries that become a
composition of unit and hole tokens only are dropped (they are short in terms of units, so storing them separately
only adds fill combinations to the search). Output: units as library entries (pure data JSON).
Usage: python3 l3s3_compress.py library.json out.json"""
import ast, json, sys
import l3_m0 as M, l3_search as LS


def runs(p):
    p = tuple(p)
    for i in range(len(p)):
        for j in range(i + 1, len(p) + 1):
            yield p[i:j]
    for t in p:
        if type(t) is tuple and t[0] == "IF":
            yield from runs(t[1]); yield from runs(t[2])
        elif type(t) is tuple and t[0] == "LOOP":
            yield from runs(t[1])


def usize(p):
    return sum(1 if (type(t) is tuple and t[0] == "U") else M.size((t,)) for t in p)


def has_hole(p):
    return any(type(t) is tuple and t[0] in ("P", "Q") for t in p) or any(
        type(t) is tuple and t[0] in ("IF", "LOOP") and has_hole(t[1] if t[0] == "LOOP" else t[1] + t[2]) for t in p)


def rewrite(p, unit, k):
    """replace canonical occurrences of unit (as a contiguous top-level run) by ("U", k)"""
    p = list(p); out = []; i = 0; L = len(unit)
    while i < len(p):
        seg = tuple(p[i:i + L])
        if len(seg) == L and LS.abstract(seg)[0] == unit:
            out.append(("U", k)); i += L
        else:
            out.append(p[i]); i += 1
    return tuple(out)


def compress(entries):
    entries = [tuple(e) for e in entries]
    units = []
    while True:
        cnt = {}
        for e in entries:
            seen = set()
            for r in runs(e):
                if any(type(t) is tuple and t[0] == "U" for t in r) or not has_hole(r):
                    continue
                c = LS.abstract(r)[0]
                if c not in seen:
                    seen.add(c); cnt[c] = cnt.get(c, 0) + 1
        best, gain = None, 0
        for c, n in cnt.items():
            s = M.size(c)
            g = n * (s - 1) - s
            if g > gain or (g == gain and best is not None and s > M.size(best)):
                best, gain = c, g
        if best is None:
            break
        k = len(units)
        units.append(best)
        entries = [rewrite(e, best, k) for e in entries]
    residual = [e for e in entries if not all(type(t) is tuple and t[0] in ("U", "P", "Q") for t in e)]
    return units, residual


if __name__ == "__main__":
    lib = [ast.literal_eval(c[0]) for c in json.load(open(sys.argv[1]))]
    units, residual = compress(lib)
    out = []
    for u in units + residual:
        if any(type(t) is tuple and t[0] == "U" for t in u):
            continue           # residual entries that still reference units are not executable alone; recorded only
        hs = M.holes(u)
        out.append([repr(u), sum(1 for h in hs if h[0] == "P"), sum(1 for h in hs if h[0] == "Q")])
    json.dump(out, open(sys.argv[2], "w"))
    print("units", [repr(u) for u in units], "residual", [repr(r) for r in residual], "library", out)
