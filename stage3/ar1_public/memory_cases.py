# Copied verbatim from Codex research/codex-architecture-evidence-20261209 @6a767fd9 (public EVAL1 materials; AR1 uses them for regression and cause diagnosis only).
"""Evaluator-owned targets for the two new dependency chains."""

from dataclasses import dataclass
from itertools import product
from random import Random


def nat_seed(n):
    return n * (n + 1) + 1


def nat_second(n):
    return nat_seed(n)**2 + 2*n


def nat_third(n):
    return 2*nat_second(n) + n*(n+1)//2


def list_seed(xs):
    return tuple(sorted(xs[1::2],reverse=True))


def list_second(xs):
    descending = list_seed(xs)
    return descending[-1:] + tuple(reversed(xs[::2]))


def list_third(xs):
    inner = list_second(xs)
    return tuple((v+1)%4 for v in inner[1:] + xs[:1])


@dataclass(frozen=True)
class Task:
    domain: str
    generation: int
    function: object
    form: str = 'regular'


TASKS = (
    Task('nat',1,nat_seed), Task('list',1,list_seed),
    Task('nat',2,nat_second), Task('list',2,list_second),
    Task('nat',3,nat_third), Task('list',3,list_third),
)


def inputs(domain, purpose):
    rng = Random(f'EVAL1-memory-2026-12-13/{domain}/{purpose}')
    if purpose=='hidden':
        if domain=='nat':
            return [*range(256),*(rng.randrange(256,2048) for _ in range(96))]
        return [*(xs for n in range(6) for xs in product(range(4),repeat=n)),
                *(tuple(rng.randrange(4) for _ in range(rng.randrange(6,22))) for _ in range(96))]
    if domain=='nat':
        return [0,1,2,*(rng.randrange(3,181) for _ in range(128))]
    return [(),(0,),(3,1),*(tuple(rng.randrange(4) for _ in range(rng.randrange(3,13))) for _ in range(128))]


def history(task, purpose):
    return list(dict.fromkeys(inputs(task.domain,f'{purpose}' if purpose=='hidden' else f'{purpose}{task.generation}')))


def initial(task):
    return [(x,task.function(x)) for x in history(task,'fit')[:16]]


def hidden(task, excluded):
    return [x for x in history(task,'hidden') if x not in excluded]
