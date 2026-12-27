"""Evaluator-side data preparation for the separation contract (never imported by an engine; prints counts only).
Source: oeis/oeisdata, commit f18a7c94008e535ffaad9ba958205dc95e3faf75 (local blobless clone).
Eligible: keyword nonn, none of fini/dead/dumb/word/cons/tabl/tabf, >= 31 listed terms, first 31 in [0, 1e15], offset >= 0,
never used in an earlier NEUMANN evaluation or development stream (OEIS53/54, F55R, AR58, AR59 streams and hidden bases),
and not a structural copy of a used or of an earlier eligible sequence (drop_copies).
Relation (label only, never given to the engine): the first or second difference of a equals another eligible sequence of the
same group over 27 consecutive terms (shifts 0-2), the AR59 rule."""
import collections, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = "/tmp/oeischk/oeisdata/seq"
BAD = {"fini", "dead", "dumb", "word", "cons", "tabl", "tabf"}


def used():
    s = set()
    for f in ("results/L3/ar53/oeis_tasks.json", "results/L3/ar54/oeis54_tasks.json", "results/L3/ar55/f55r_tasks.json"):
        s |= {o["id"] for o in json.load(open(os.path.join(HERE, f)))["tasks"]}
    for f, ks in (("results/L3/ar58/streams.json", ("REL", "REV", "UNREL")), ("results/L3/ar59/streams59.json", ("REL59", "HID59", "UNREL59"))):
        d = json.load(open(os.path.join(HERE, f)))
        for k in ks:
            s |= {o["id"] for o in d[k]}
        s |= set(d.get("hidden_bases", []))
        for v in d.get("human", {}).values():
            s |= {o["id"] for o in v}
    return s


def load(blocks, skip):
    D = {}
    for b in blocks:
        for f in sorted(os.listdir(os.path.join(SRC, b))):
            a = f[:-4]
            if a in skip:
                continue
            t = open(os.path.join(SRC, b, f), encoding="utf-8", errors="replace").read()
            kw = set((re.findall(r"^%K \S+ (.*)$", t, re.M) or [""])[0].split(","))
            if "nonn" not in kw or kw & BAD:
                continue
            try:
                v = [int(x) for x in "".join(re.findall(r"^%[STU] \S+ (.*)$", t, re.M)).replace(" ", "").strip(",").split(",") if x]
                off = int(re.findall(r"^%O \S+ (-?\d+)", t, re.M)[0])
            except Exception:
                continue
            if len(v) >= 31 and off >= 0 and min(v[:31]) >= 0 and max(v[:31]) <= 10 ** 15:
                D[a] = {"off": off, "vals": v[:31], "N": (re.findall(r"^%N \S+ (.*)$", t, re.M) or [""])[0]}
    return D


def drop_copies(D, skip):
    """remove structural copies: sequences sharing 16 equal consecutive terms (start shifts 0-2) with a used sequence or with an
    eligible sequence of lower A-number"""
    raw = load(sorted({a[:4] for a in skip}), set())
    seen, out, n = set(), {}, [0, 0]
    win = lambda v: [tuple(v[s:s + 16]) for s in range(3)]
    for a in skip:
        if a in raw:
            seen.update(win(raw[a]["vals"]))
    old = set(seen)
    for a in sorted(D):
        w = win(D[a]["vals"])
        if any(x in seen for x in w):
            n[0 if any(x in old for x in w) else 1] += 1
            continue
        seen.update(w); out[a] = D[a]
    return out, n


def relations(D):
    idx = collections.defaultdict(list)
    for a, d in D.items():
        for s in range(3):
            k = tuple(d["vals"][s:s + 12])
            if len(set(k)) > 3:
                idx[k].append((a, s))
    out = []
    for a, d in D.items():
        v = d["vals"]
        for order in (1, 2):
            v = [y - x for x, y in zip(v, v[1:])]
            for s in range(3):
                for b, sb in idx.get(tuple(v[s:s + 12]), ()):
                    n = min(len(v) - s, len(D[b]["vals"]) - sb, 27)
                    if b != a and n >= 26 and v[s:s + n] == D[b]["vals"][sb:sb + n]:
                        out.append((a, b, order))
    return sorted(set(out))


if __name__ == "__main__" and sys.argv[1] == "count":
    sk = used()
    for lo, hi in [tuple(map(int, x.split("-"))) for x in sys.argv[2:]]:
        D = load([f"A{i:03d}" for i in range(lo, hi + 1)], sk)
        P = relations(D)
        linked = {x for a, b, _ in P for x in (a, b)}
        print(f"A{lo:03d}-A{hi:03d}: eligible {len(D)}, relation pairs {len(P)}, linked sequences {len(linked)}, dependents {len({a for a, _, _ in P})}", flush=True)


def shared(D, minlen=20, distinct=4):
    """evaluator label: pairs (a, i, b, j), i, j in 0..2 not both 0: the i-th difference table of a equals the j-th difference
    table of b on >= minlen consecutive terms (start shifts 0-2), with >= distinct values among them"""
    idx, T = collections.defaultdict(list), {}
    for a, d in D.items():
        v = d["vals"]
        for i in range(3):
            T[a, i] = v
            for s in range(3):
                k = tuple(v[s:s + 12])
                if len(set(k)) >= distinct and min(v) >= 0:
                    idx[k].append((a, i, s))
            v = [y - x for x, y in zip(v, v[1:])]
    out = set()
    for g in idx.values():
        if len(g) < 2 or len(g) > 200:
            continue
        for x in range(len(g)):
            for y in range(x + 1, len(g)):
                (a, i, s), (b, j, t) = g[x], g[y]
                if a == b or (i, j) == (0, 0):
                    continue
                n = min(len(T[a, i]) - s, len(T[b, j]) - t)
                if n >= minlen and T[a, i][s:s + n] == T[b, j][t:t + n]:
                    out.add((a, i, b, j) if a < b else (b, j, a, i))
    return sorted(out)


if __name__ == "__main__" and sys.argv[1] == "scan":
    import pickle
    sk = used()
    lo, hi = int(sys.argv[2]), int(sys.argv[3])
    D, n = drop_copies(load([f"A{i:03d}" for i in range(lo, hi + 1)], sk), sk)
    print("removed copies of used sequences", n[0], "of earlier eligible sequences", n[1])
    P, Q = relations(D), shared(D)
    pickle.dump((D, P, Q), open(f"/tmp/sep_scan_{lo}_{hi}.pkl", "wb"))
    by = collections.Counter()
    for x in {z for a, _, b, _ in Q for z in (a, b)}:
        by[int(x[1:4]) // 20 * 20] += 1
    print("eligible", len(D), "base relations", len(P), "linked", len({x for a, b, _ in P for x in (a, b)}),
          "shared-table pairs", len(Q), "linked by shared tables", len({z for a, _, b, _ in Q for z in (a, b)}), "by 20-block range", dict(sorted(by.items())))


RANGES = ((15, 49), (50, 84), (85, 119), (120, 159), (160, 199))
SEED, N_LINK, RUNS, RUN = "SEP-2026-12-22", 600, 6, 50


def streams(D, Q):
    """five independent groups (disjoint block ranges), each a related stream and a control.
    NAT (control, almost no relatives): 6 runs of 50 consecutive eligible sequences, each from a different random block and
    a random start, in A-number order. LINK (related): whole components of the shared-table relation (NAT sequences removed)
    in random order until >= 600 tasks, then sorted by A-number. No engine is involved in any choice."""
    import random
    out, info = {}, {}
    for g, (lo, hi) in enumerate(RANGES, 1):
        r = random.Random(f"{SEED}-{g}")
        ids = sorted(a for a in D if lo <= int(a[1:4]) <= hi)
        byb = collections.defaultdict(list)
        for a in ids:
            byb[a[:4]].append(a)
        nat = []
        for b in r.sample(sorted(b for b in byb if len(byb[b]) >= RUN), RUNS):
            k = r.randrange(len(byb[b]) - RUN + 1); nat += byb[b][k:k + RUN]
        ok = set(ids) - set(nat)
        adj = collections.defaultdict(set)
        for a, i, b, j in Q:
            if a in ok and b in ok:
                adj[a].add(b); adj[b].add(a)
        comps, seen = [], set()
        for x in sorted(adj):
            if x in seen:
                continue
            c, st = set(), [x]
            while st:
                y = st.pop()
                if y not in c:
                    c.add(y); st.extend(adj[y])
            seen |= c; comps.append(sorted(c))
        r.shuffle(comps)
        link = []
        for c in comps:
            if len(link) >= N_LINK:
                break
            link += c
        out[f"LINK{g}"], out[f"NAT{g}"] = sorted(link), sorted(nat)
        for s in (f"LINK{g}", f"NAT{g}"):
            pos = {a: k for k, a in enumerate(out[s])}
            near = {}
            for a, i, b, j in Q:
                if a in pos and b in pos:
                    x, y = sorted((pos[a], pos[b])); near[y] = min(near.get(y, 10 ** 9), y - x)
            info[s] = {"tasks": len(out[s]), "blocks": len({a[:4] for a in out[s]}), "DEP (an earlier relative)": len(near),
                       "DEP within 30 tasks": sum(v <= 30 for v in near.values())}
            out[s] = [(a, None if pos[a] not in near else near[pos[a]]) for a in out[s]]
    return out, info


if __name__ == "__main__" and sys.argv[1] == "freeze":
    import hashlib, pickle
    D, P, Q = pickle.load(open("/tmp/sep_scan_15_199.pkl", "rb"))
    out, info = streams(D, Q)
    dst = os.path.join(HERE, "results/L3/sep"); os.makedirs(dst, exist_ok=True)
    allids = [a for v in out.values() for a, _ in v]
    assert len(allids) == len(set(allids)) and not set(allids) & used()
    fit = {s: [{"id": a, "offset": D[a]["off"], "fit": D[a]["vals"][:16], "judged_idx": [D[a]["off"] + j for j in range(16, 30)]} for a, _ in v] for s, v in out.items()}
    truth = {s: [{"id": a, "offset": D[a]["off"], "judged": D[a]["vals"][16:30], "nearest_earlier_relative": n} for a, n in v] for s, v in out.items()}
    for name, x in (("sep_fit.json", fit), ("sep_truth.json", truth)):
        json.dump(x, open(os.path.join(dst, name), "w"))
        print(name, hashlib.sha256(open(os.path.join(dst, name), "rb").read()).hexdigest())
    for s, v in info.items():
        print(s, v)
    print("total", len(allids))
