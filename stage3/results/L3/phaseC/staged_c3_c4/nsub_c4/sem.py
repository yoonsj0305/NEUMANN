"""Evaluation semantics as an explicit, immutable object (no module state). AR58 natural-number semantics:
operations of loop3_suite.NAT read once (never through loop2/loop3 globals); a value is admitted only if it is not
None and <= 10**15, checked at every node. Three kinds of bottom are distinguished and counted, never merged:
  DOMAIN    the operation is undefined there (div/mod by 0 -> None)
  RESOURCE  the value exceeds the representation bound (> 10**15): a resource limit, not undefinedness
  ERROR     the operation raised (not observed in this semantics; kept as its own kind)
The AR58 search treats all three as 'not a candidate' (preserved); the kinds are reported separately."""
import math
from types import MappingProxyType

BOUND = 10 ** 15
DOMAIN, RESOURCE, ERROR = "domain", "resource", "error"
# bound-check deduplication of C-2 (only when every leaf value is a non-negative integer <= BOUND; then every value in
# the bank is one, since all operations preserve non-negative integers): results of these operations cannot exceed the
# larger input, so only None (div/mod by 0) must be tested; the other operations (inc dbl sq add mul) never return
# None on integers, so only the bound must be tested (max(w) > BOUND)
NONINCREASING = frozenset({"dec", "half", "sub", "div", "mod", "max", "min"})


# the AR58 natural-number operations, owned by the substrate (the same definitions as loop3_suite.NAT, which other
# modules can rebind through loop2/loop3 globals; nothing here reads those)
_U = MappingProxyType({"inc": lambda n: n + 1, "dec": lambda n: max(0, n - 1), "dbl": lambda n: 2 * n, "half": lambda n: n // 2,
      "sq": lambda n: n * n})
_B = MappingProxyType({"add": lambda a, b: a + b, "sub": lambda a, b: max(0, a - b), "mul": lambda a, b: a * b,
      "div": lambda a, b: a // b if b else None, "mod": lambda a, b: a % b if b else None, "max": max, "min": min})


class NatAR58:
    id = "nat-ar58-pernode-1e15"

    def __init__(self, counter=None):
        U, B = dict(_U), dict(_B)
        if counter is not None:                       # work-unit mode: count every element application
            U = {k: _count(f, counter) for k, f in U.items()}
            B = {k: _count(f, counter) for k, f in B.items()}
        self.U, self.B = U, B
        self.Ui, self.Bi = list(U.items()), list(B.items())

    @staticmethod
    def big(v):
        return v is None or v > BOUND

    @staticmethod
    def vbits(v):                                      # l3s7 vbits for integers (pure)
        return 2 * int(math.log2(v + 1)) + 1

    def dl(self, vals):
        return sum(self.vbits(v) for v in vals)


def _count(f, counter):
    def g(*a):
        counter[0] += 1
        return f(*a)
    return g
