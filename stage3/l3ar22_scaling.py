"""AR22 P0-C: growth of the enumerative set representation with the carrier size n of rel (1..4): universe size,
lattice (join-irreducibles), automorphisms, CPU and peak memory per stage (cap 120 s per stage); orbit-compressed JI test.
Usage: python3 l3ar22_scaling.py"""
import json, time, tracemalloc, itertools
import loop2, loop3
import l3struct as LS

CAP = 120.0


def stage(fn):
    tracemalloc.start()
    t0 = time.process_time()
    try:
        out = fn()
        ok = True
    except TimeoutError:
        out, ok = None, False
    cpu = time.process_time() - t0
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return out, {"cpu": round(cpu, 3), "peak_mb": round(peak / 2 ** 20, 2), "completed": ok}


def lattice_capped(f, V):
    t0 = time.process_time()
    leq = lambda a, b: LS.ap(f, a, b) == b
    JI, mins = [], []
    for k, x in enumerate(V):
        if time.process_time() - t0 > CAP:
            raise TimeoutError
        below = [a for a in V if a != x and leq(a, x)]
        if not below:
            mins.append(x); continue
        j = below[0]
        for a in below[1:]:
            j = LS.ap(f, j, a)
        if j != x:
            JI.append(x)
    return JI, mins


def main():
    loop3.set_dom("rel")
    U, B = dict(loop2.UNARY), dict(loop2.BINARY)
    union = B["union"]
    res = {}
    for n in (1, 2, 3, 4):
        size = 2 ** (n * n)
        row = {"n": n, "universe": size}
        V, st = stage(lambda: [(n, m) for m in range(size)])
        row["enumerate"] = st
        lat, st = stage(lambda: lattice_capped(union, V))
        row["lattice"] = st
        if lat:
            row["JI"], row["minima"] = len(lat[0]), len(lat[1])
        if size <= 512:
            aut, st = stage(lambda: LS.automorphisms(V, U, B))
            row["automorphisms"] = dict(st, count=len(aut) if aut else None)
            # orbit-compressed JI test: only one representative per automorphism orbit is tested
            def orbit_ji():
                idx = {v: i for i, v in enumerate(V)}
                seen, reps = set(), []
                for v in V:
                    if v in seen:
                        continue
                    o = {V[s[idx[v]]] for s in aut}
                    seen |= o; reps.append((v, len(o)))
                leq = lambda a, b: LS.ap(union, a, b) == b
                ji = 0
                for v, w in reps:
                    below = [a for a in V if a != v and leq(a, v)]
                    if below:
                        j = below[0]
                        for a in below[1:]:
                            j = LS.ap(union, j, a)
                        if j != v:
                            ji += w
                return len(reps), ji
            o, st = stage(orbit_ji)
            row["orbit_lattice"] = dict(st, orbits=o and o[0], JI=o and o[1])
        else:
            row["automorphisms"] = {"completed": False, "reason": f"pairwise operation tables need {size}^2 = {size * size:,} entries"}
        res[n] = row
        print(json.dumps(row), flush=True)
    json.dump(res, open("results/L3/ar22/scaling.json", "w"), indent=1)


if __name__ == "__main__":
    main()
