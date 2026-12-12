import json, os, sys, time
import loop2, loop3, loop3_suite as S, l3_learn as L
FAMS = []
SEEDS = ['dev1', 'dev2', 'dev3', 'dev4']
MAXSIZE = 3

def terms(k=MAXSIZE):
    by = {0: ['x', 'y']}
    out = []
    for s in range(1, k + 1):
        cur = [(op, p) for op in loop2.UNARY for p in by[s - 1]]
        cur += [(op, p, q) for op in loop2.BINARY for s1 in range(s) for p in by[s1] for q in by[s - 1 - s1]]
        by[s] = cur
        out += [(t, s) for t in cur]
    return out

def ev(t, x, y):
    if t == 'x':
        return x
    if t == 'y':
        return y
    try:
        if len(t) == 2:
            a = ev(t[1], x, y)
            return None if a is None else loop2.UNARY[t[0]](a)
        a, b = (ev(t[1], x, y), ev(t[2], x, y))
        return None if a is None or b is None else loop2.BINARY[t[0]](a, b)
    except Exception:
        return None

def polarity(t, pol=1):
    if t == 'y':
        return {pol}
    if t == 'x':
        return set()
    if t[0] == 'ident':
        return set()
    if t[0] == 'comp':
        return polarity(t[1], -pol)
    out = set()
    for c in t[1:]:
        out |= polarity(c, pol)
    return out

def sub(a, b):
    return a[0] == b[0] and a[1] & ~b[1] == 0

def full(n):
    return (n, (1 << n * n) - 1)

def least_model(lows, x, cap=200):
    y = (x[0], 0)
    for _ in range(cap):
        m = y[1]
        for t in lows:
            v = ev(t, x, y)
            if v is None:
                return None
            m |= v[1]
        if m == y[1]:
            return y
        y = (x[0], m)
    return None

def greatest_model(ups, x, cap=200):
    y = full(x[0])
    for _ in range(cap):
        m = y[1]
        for t in ups:
            v = ev(t, x, y)
            if v is None:
                return None
            m &= v[1]
        if m == y[1]:
            return y
        y = (x[0], m)
    return None

def discover(obs, T):
    lows, ups, n_eval = ([], [], 0)
    for t, s in T:
        pol = polarity(t)
        if -1 in pol:
            continue
        lo = up = True
        for x, y in obs:
            n_eval += 1
            v = ev(t, x, y)
            if v is None:
                lo = up = False
                break
            if lo and (not sub(v, y)):
                lo = False
            if up and (not sub(y, v)):
                up = False
            if not lo and (not up):
                break
        if lo and t != 'y':
            lows.append((t, s))
        if up and t != 'y':
            ups.append((t, s))

    def dedup(laws):
        seen, out = (set(), [])
        for t, s in sorted(laws, key=lambda z: (z[1], repr(z[0]))):
            vec = tuple((ev(t, x, y) for x, y in obs))
            if vec in seen:
                continue
            seen.add(vec)
            out.append((t, s))
        return out
    return (dedup(lows), dedup(ups), n_eval)

def determines(kind, laws, obs):
    f = least_model if kind == 'lfp' else greatest_model
    for x, y in obs:
        if f([t for t, _ in laws], x) != y:
            return False
    return True

def minimize(kind, laws, obs):
    keep = sorted(laws, key=lambda z: (z[1], repr(z[0])))
    for law in sorted(laws, key=lambda z: (-z[1], repr(z[0]))):
        trial = [l for l in keep if l != law]
        if determines(kind, trial, obs):
            keep = trial
    necessary = all((not determines(kind, [l for l in keep if l != law], obs) for law in keep))
    return (keep, necessary)

def axiomatize(obs, T):
    lows, ups, n_eval = discover(obs, T)
    for kind, laws in (('lfp', lows), ('gfp', ups)):
        if laws and determines(kind, laws, obs):
            ax, nec = minimize(kind, laws, obs)
            return {'kind': kind, 'axioms': [repr(t) for t, _ in ax], 'necessary': nec, 'n_lower': len(lows), 'n_upper': len(ups), 'n_eval': n_eval}
    return {'kind': None, 'n_lower': len(lows), 'n_upper': len(ups), 'n_eval': n_eval}

def model_fn(system):
    import ast
    laws = [ast.literal_eval(a) if a not in ('x', 'y') else a for a in system['axioms']]
    f = least_model if system['kind'] == 'lfp' else greatest_model
    return lambda x: f(laws, x)

def define(obs, concepts, k=MAXSIZE):
    for cname, zf in concepts:
        zs = [zf(x) for x, _ in obs]
        if any((z is None for z in zs)):
            continue
        for t, s in terms(k):
            ok = True
            for (x, y), z in zip(obs, zs):
                if ev(t, x, z) != y:
                    ok = False
                    break
            if ok:
                return {'concept': cname, 'definition': repr(t), 'size': s}
    return None

def observations(fam, seed, with_af, q):
    ref = S.FAMILIES['rel'][fam]
    task = S.make_task(loop2.DOM, ref, f'{seed}:{fam}')
    obs = [(x, y) for p in ('train', 'test', 'valid') for x, y in task[p]]
    if with_af:
        for x in L.af_inputs('rel'):
            q['n'] += 1
            obs.append((x, ref(x)))
    return obs
