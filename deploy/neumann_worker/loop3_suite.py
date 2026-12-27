import hashlib, math, random

def R(n, edges):
    m = 0
    for i, j in edges:
        m |= 1 << i * n + j
    return (n, m)

def edges(r):
    n, m = r
    out = []
    while m:
        b = m & -m
        k = b.bit_length() - 1
        out.append(divmod(k, n))
        m ^= b
    return out

def _full(n):
    return (1 << n * n) - 1

def _conv(r):
    n, m = r
    t = 0
    while m:
        b = m & -m
        k = b.bit_length() - 1
        i, j = divmod(k, n)
        t |= 1 << j * n + i
        m ^= b
    return (n, t)

def _comp(r):
    n, m = r
    return (n, _full(n) ^ m)

def _ident(r):
    n, _ = r
    return (n, sum((1 << i * n + i for i in range(n))))

def _union(a, b):
    if a[0] != b[0]:
        return None
    return (a[0], a[1] | b[1])

def _inter(a, b):
    if a[0] != b[0]:
        return None
    return (a[0], a[1] & b[1])

def _compose(a, b):
    if a[0] != b[0]:
        return None
    n = a[0]
    row = (1 << n) - 1
    brows = [b[1] >> j * n & row for j in range(n)]
    out = 0
    for i in range(n):
        ai = a[1] >> i * n & row
        acc = 0
        while ai:
            lb = ai & -ai
            acc |= brows[lb.bit_length() - 1]
            ai ^= lb
        out |= acc << i * n
    return (n, out)

def _universe_rel(maxn=3):
    return [(n, mask) for n in range(1, maxn + 1) for mask in range(1 << n * n)]

def _rand_rel(r, lo, hi, dens=None):
    n = r.randint(lo, hi)
    d = dens if dens is not None else r.choice([0.15, 0.25, 0.35])
    m = 0
    for i in range(n):
        for j in range(n):
            if r.random() < d:
                m |= 1 << i * n + j
    return (n, m)
REL = {'U': {'conv': _conv, 'comp': _comp, 'ident': _ident}, 'B': {'union': _union, 'inter': _inter, 'compose': _compose}, 'big': lambda v: v[0] > 40, 'bad_out': lambda v: False, 'inp': {'train': lambda r: _rand_rel(r, 3, 4), 'test': lambda r: _rand_rel(r, 5, 7), 'valid': lambda r: _rand_rel(r, 8, 9), 'final': lambda r: _rand_rel(r, 11, 14), 'probe': lambda r: _rand_rel(r, 2, 9)}}
NAT = {'U': {'inc': lambda n: n + 1, 'dec': lambda n: max(0, n - 1), 'dbl': lambda n: 2 * n, 'half': lambda n: n // 2, 'sq': lambda n: n * n}, 'B': {'add': lambda a, b: a + b, 'sub': lambda a, b: max(0, a - b), 'mul': lambda a, b: a * b, 'div': lambda a, b: a // b if b else None, 'mod': lambda a, b: a % b if b else None, 'max': max, 'min': min}, 'big': lambda v: v is None or v > 10 ** 15, 'bad_out': lambda v: False, 'inp': {'train': lambda r: r.randrange(0, 21), 'test': lambda r: r.randrange(21, 201), 'valid': lambda r: r.randrange(201, 1001), 'final': lambda r: r.randrange(1001, 10 ** 6), 'probe': lambda r: r.choice([r.randrange(0, 40), r.randrange(40, 10 ** 5)])}}

def _tc(r):
    cur = r
    while True:
        nxt = _union(cur, _compose(cur, cur))
        if nxt == cur:
            return cur
        cur = nxt

def _sym(r):
    return _union(r, _conv(r))
FAMILIES = {}
DOMAINS = {'rel': REL, 'nat': NAT}
UNIVERSE = {'rel': lambda: _universe_rel(3), 'nat': lambda: list(range(4096))}
