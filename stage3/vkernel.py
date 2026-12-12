"""Independent verification kernel (directive 2026-12-09, point 6).

Independence: imports NOTHING from the learner (loop2/loop3*). Every substrate operation is re-implemented here; the
relation domain uses the original (n, frozenset-of-pairs) semantics, a second implementation of the bitmask one the
learner runs on (N-version check). Programs arrive as plain nested tuples; learned operators are expanded from the
definitions shipped with the claim.

Scope: a claim is "for every x in D, P(x) == ref(x)" for an EXPLICIT finite domain D. The kernel returns a certificate
naming D and its size. Status VERIFIED_ON(D) never extends beyond D; outside D a solution stays OBSERVED.
"""
import ast, hashlib, itertools


# ---------------------------------------------------------------- independent semantics
def _rel_in(v):
    """learner's (n, mask) -> kernel's (n, frozenset)"""
    n, m = v
    return (n, frozenset((k // n, k % n) for k in range(n * n) if m >> k & 1))


def _rel_out(r):
    n, e = r
    m = 0
    for i, j in e:
        m |= 1 << (i * n + j)
    return (n, m)


REL_U = {"conv": lambda r: (r[0], frozenset((j, i) for i, j in r[1])),
         "comp": lambda r: (r[0], frozenset((i, j) for i in range(r[0]) for j in range(r[0])) - r[1]),
         "ident": lambda r: (r[0], frozenset((i, i) for i in range(r[0])))}


def _rcompose(a, b):
    if a[0] != b[0]:
        return None
    return (a[0], frozenset((i, k) for i, j in a[1] for j2, k in b[1] if j == j2))


REL_B = {"union": lambda a, b: None if a[0] != b[0] else (a[0], a[1] | b[1]),
         "inter": lambda a, b: None if a[0] != b[0] else (a[0], a[1] & b[1]),
         "compose": _rcompose}
NAT_U = {"inc": lambda n: n + 1, "dec": lambda n: n - 1 if n > 0 else 0, "dbl": lambda n: n + n,
         "half": lambda n: n >> 1, "sq": lambda n: n * n}
NAT_B = {"add": lambda a, b: a + b, "sub": lambda a, b: a - b if a > b else 0, "mul": lambda a, b: a * b,
         "div": lambda a, b: None if b == 0 else a // b, "mod": lambda a, b: None if b == 0 else a % b,
         "max": lambda a, b: a if a >= b else b, "min": lambda a, b: a if a <= b else b}


def _il(a, b):
    out = []
    for i in range(max(len(a), len(b))):
        if i < len(a):
            out.append(a[i])
        if i < len(b):
            out.append(b[i])
    return tuple(out)


def _dedup(a):
    seen, out = set(), []
    for t in a:
        if t not in seen:
            seen.add(t); out.append(t)
    return tuple(out)


LIST_U = {"rev": lambda a: tuple(reversed(a)), "sort": lambda a: tuple(sorted(a)), "tail": lambda a: a[1:],
          "init": lambda a: a[:-1], "evens": lambda a: tuple(a[i] for i in range(0, len(a), 2)),
          "odds": lambda a: tuple(a[i] for i in range(1, len(a), 2)), "rotl": lambda a: a[1:] + a[:1],
          "rotr": lambda a: a[-1:] + a[:-1], "dup": lambda a: tuple(t for t in a for _ in "ab"), "dedup": _dedup,
          "head": lambda a: a[:1], "last": lambda a: a[-1:], "inc": lambda a: tuple((t + 1) % 4 for t in a)}
LIST_B = {"cat": lambda a, b: a + b, "il": _il}
SEM = {"rel": (REL_U, REL_B, lambda v: v[0] > 40), "nat": (NAT_U, NAT_B, lambda v: v > 10 ** 15),
       "list": (LIST_U, LIST_B, lambda v: len(v) > 200)}
FIX_STEPS = 64


class Kernel:
    def __init__(self, dom, learned=()):
        self.dom = dom
        self.U, self.B, self.big = SEM[dom]
        self.learned = [ast.literal_eval(p) if isinstance(p, str) else p for p in learned]

    def ev(self, p, x, r=None):
        if p == "x":
            return x
        if p == "r":
            return r
        h = p[0]
        if h in ("rec", "reccond"):
            return self.rec(p, x)
        if h == "I":
            a = self.ev(p[2], x, r)
            return None if a is None else self.ev(self.learned[p[1]], a)
        if isinstance(h, str) and h.startswith("fix["):
            g = ast.literal_eval(h[4:-1])
            v = self.ev(p[1], x, r)
            for _ in range(FIX_STEPS):
                if v is None:
                    return None
                w = self.ev(g, v)
                if w is None:
                    return None
                if w == v:
                    return v
                v = w
            return None
        if len(p) == 2:
            a = self.ev(p[1], x, r)
            if a is None:
                return None
            out = self.U[h](a)
        else:
            a, b = self.ev(p[1], x, r), self.ev(p[2], x, r)
            if a is None or b is None:
                return None
            out = self.B[h](a, b)
        if out is None or self.big(out):
            return None
        return out

    def rec(self, p, x):
        """("rec", h, base, F) : y(u) = base if h(u) == u else F(u, y(h u))
           ("reccond", h, base, A, B, P, Q) : ... A(u, r) if P(u, r) == Q(u, r) else B(u, r)
           base is the claimed value at h's fixed point; part of the claim, checked like everything else"""
        h, base = self.U[p[1]], p[2]
        chain = [x]
        for _ in range(4096):
            w = h(chain[-1])
            if w is None or self.big(w):
                return None
            if w == chain[-1]:
                break
            chain.append(w)
        else:
            return None
        r = base
        for u in reversed(chain[:-1]):
            if p[0] == "rec":
                r = self.ev(p[3], u, r)
            else:
                r = self.ev(p[3], u, r) if self.ev(p[5], u, r) == self.ev(p[6], u, r) else self.ev(p[4], u, r)
            if r is None:
                return None
        return r

    def run(self, prog, x):
        """prog in the learner's syntax; x in the learner's representation"""
        p = ast.literal_eval(prog) if isinstance(prog, str) and prog != "x" else prog   # bare "x" is the input
        if self.dom == "rel":
            r = self.ev(p, _rel_in(x))
            return None if r is None else _rel_out(r)
        return self.ev(p, x)


def domain(dom, spec):
    """explicit finite domains (the scope of a certificate)"""
    if dom == "nat":
        lo, hi = spec
        return list(range(lo, hi + 1)), f"nat [{lo}, {hi}]"
    if dom == "list":
        lo, hi = spec
        out = []
        for L in range(lo, hi + 1):
            out += list(itertools.product(range(4), repeat=L))
        return out, f"lists over {{0..3}} of length {lo}..{hi}"
    if dom == "rel":
        lo, hi = spec
        return [(n, m) for n in range(lo, hi + 1) for m in range(1 << (n * n))], f"all relations on n={lo}..{hi} nodes"


# ---------------------------------------------------------------- certification core (SR1, directive 2026-12-10 point 2)
# Every input of D is classified; a certificate is issued only when EVERY input of D was checked and is OK.
#   OK            reference and candidate both return a value and the values are equal
#   MISMATCH      both return values, values differ                       -> REFUTED
#   CAND_FAIL     reference returns a value, candidate fails (None/raise)  -> REFUTED
#   REF_ERROR     reference raises or returns None (candidate failing too is NOT a match)
#   UNCHECKED     not reached (input budget exhausted)
# status: VERIFIED_ON_DOMAIN (all OK) > REFUTED (any MISMATCH/CAND_FAIL) > REFERENCE_ERROR (any REF_ERROR) > INCOMPLETE
KERNEL_HASH = None


def _khash():
    global KERNEL_HASH
    if KERNEL_HASH is None:
        KERNEL_HASH = hashlib.sha256(open(__file__, "rb").read()).hexdigest()[:12]
    return KERNEL_HASH


def certify_core(D, desc, cand, ref, max_inputs=None, claim="C(x) == ref(x)"):
    counts = {"OK": 0, "MISMATCH": 0, "CAND_FAIL": 0, "REF_ERROR": 0, "UNCHECKED": 0}
    first = {}
    for i, x in enumerate(D):
        if max_inputs is not None and i >= max_inputs:
            counts["UNCHECKED"] = len(D) - i
            break
        try:
            y = ref(x)
        except Exception:
            y = None
        try:
            c = cand(x)
        except Exception:
            c = None
        if y is None:
            k = "REF_ERROR"
        elif c is None:
            k = "CAND_FAIL"
        elif c != y:
            k = "MISMATCH"
        else:
            k = "OK"
        counts[k] += 1
        if k != "OK" and k not in first:
            first[k] = repr(x)[:120]
    if counts["OK"] == len(D):
        status = "VERIFIED_ON_DOMAIN"
    elif counts["MISMATCH"] or counts["CAND_FAIL"]:
        status = "REFUTED"
    elif counts["REF_ERROR"]:
        status = "REFERENCE_ERROR"
    else:
        status = "INCOMPLETE"
    cex = first.get("MISMATCH") or first.get("CAND_FAIL")
    return {"claim": f"forall x in {desc}: {claim}", "domain_size": len(D), "status": status, "counts": counts,
            "first": first, "counterexample": cex, "kernel": _khash(),
            "scope_note": "nothing is claimed outside the stated domain; certificate only if every input is OK"}


def certify(dom, prog, learned, ref, spec, max_inputs=None):
    """certificate for 'for all x in D: prog(x) == ref(x)' (ref = the task's reference implementation)"""
    K = Kernel(dom, learned)
    D, desc = domain(dom, spec)
    c = certify_core(D, desc, lambda x: K.run(prog, x), ref, max_inputs, "P(x) == ref(x)")
    c["id"] = hashlib.sha256(f"{dom}|{prog}|{desc}".encode()).hexdigest()[:12]
    return c


# ---------------------------------------------------------------- M0 combinators (independent re-implementation)
class _Stop(Exception):
    pass


def _m0(prog, st, K, fp, fq, steps):
    for t in prog:
        steps[0] -= 1
        if steps[0] < 0 or len(st) > 64:
            raise _Stop
        if t == "DUP":
            st.append(st[-1])
        elif t == "SWAP":
            a = st.pop(); b = st.pop(); st.append(a); st.append(b)
        elif t == "OVER":
            st.append(st[-2])
        elif t == "DROP":
            st.pop()
        elif t == "EQ":
            b = st.pop(); a = st.pop()
            if isinstance(a, bool) or isinstance(b, bool):
                raise _Stop
            st.append(a == b)
        elif t == "BOTTOM":
            st.append(len(st) == 1)
        elif t[0] == "P":
            v = st.pop()
            if isinstance(v, bool):
                raise _Stop
            w = K.run(fp[t[1]], v)
            if w is None:
                raise _Stop
            st.append(w)
        elif t[0] == "Q":
            r = st.pop(); u = st.pop()
            if isinstance(u, bool) or isinstance(r, bool):
                raise _Stop
            w = K.run2(fq[t[1]], u, r)
            if w is None:
                raise _Stop
            st.append(w)
        elif t[0] == "IF":
            b = st.pop()
            if not isinstance(b, bool):
                raise _Stop
            _m0(t[1] if b else t[2], st, K, fp, fq, steps)
        elif t[0] == "LOOP":
            for _ in range(64):
                _m0(t[1], st, K, fp, fq, steps)
                b = st.pop()
                if not isinstance(b, bool):
                    raise _Stop
                if b:
                    break
            else:
                raise _Stop
        else:
            raise _Stop


def _run2(self, t, u, r):
    """two-variable object term (leaves u, r) in the kernel's own semantics (learner representation in/out)"""
    if self.dom == "rel":
        u, r = _rel_in(u), _rel_in(r)
    def ev(p):
        if p == "u":
            return u
        if p == "r":
            return r
        if len(p) == 2:
            a = ev(p[1])
            out = None if a is None else self.U[p[0]](a)
        else:
            a, b = ev(p[1]), ev(p[2])
            out = None if a is None or b is None else self.B[p[0]](a, b)
        return None if out is None or self.big(out) else out
    try:
        v = ev(t)
    except Exception:
        return None
    return None if v is None else (_rel_out(v) if self.dom == "rel" else v)


Kernel.run2 = _run2


def run_m0(K, comb, fp, fq, x):
    st = [x]
    try:
        _m0(comb, st, K, fp, fq, [4096])
    except (_Stop, IndexError, TypeError, ValueError, ZeroDivisionError):
        return None
    if len(st) != 1 or isinstance(st[0], bool):
        return None
    return st[0]


def _parse(p):
    """program text -> term; already-parsed terms and the bare leaves x / u / r are kept as they are"""
    if isinstance(p, str) and p not in ("x", "u", "r"):
        return ast.literal_eval(p)
    return p


def certify_m0(dom, comb, fp, fq, ref, spec, max_inputs=None):
    """certificate for 'for all x in D: comb[fp, fq](x) == ref(x)'; fp: one-variable object programs, fq: two-variable
    terms over u, r. Termination is claimed only on D (step bound 4096, loop bound 64)."""
    K = Kernel(dom)
    fp = [_parse(p) for p in fp]
    fq = [_parse(p) for p in fq]
    D, desc = domain(dom, spec)
    return certify_core(D, desc, lambda x: run_m0(K, comb, fp, fq, x), ref, max_inputs,
                        "C(x) == ref(x) (terminating within 4096 steps)")
