# Copied verbatim from Codex research/codex-architecture-evidence-20261209 @6a767fd9 (public EVAL1 materials; AR1 uses them for regression and cause diagnosis only).
"""Evaluator-owned target definitions. Never imported by an evaluated child."""

from dataclasses import dataclass
from itertools import product
from random import Random


def paths(value, length):
    n, mask = value
    adj = [{v for v in range(n) if mask & (1 << (u*n+v))} for u in range(n)]
    result = 0
    for u in range(n):
        reached = {u}
        for _ in range(length):
            reached = set().union(*(adj[v] for v in reached))
        result |= sum(1 << (u*n+v) for v in reached)
    return result


def transpose(n, mask):
    return sum(1 << (j*n+i) for i in range(n) for j in range(n) if mask & (1 << (i*n+j)))


def row_from_pointer(value):
    (n, mask), p = value
    return n, mask & (((1 << n)-1) << (p*n))


def best_node(value):
    n, mask = value
    return max(range(n), key=lambda u: (sum(bool(mask & (1 << (u*n+v))) for v in range(n)), -u))


def adjacent(value):
    (n, mask), p = value
    return tuple(v for v in range(n) if mask & (1 << (p*n+v)))


@dataclass(frozen=True)
class Task:
    generation: int
    domain: str
    track: str
    name: str
    function: object
    form: str = 'regular'


TASKS = (
    Task(1,'rel','growth','four_step', lambda r:(r[0],paths(r,4))),
    Task(1,'rel','general','shared_predecessor_edges',lambda r:(r[0],shared_edges(r))),
    Task(1,'nat','general','triple_plus_seven',lambda n:3*n+7),
    Task(1,'list','general','drop_two_reverse',lambda a:a[2:][::-1]),
    Task(1,'rel','representation','pointer_row',row_from_pointer,'pointer'),
    Task(2,'rel','growth','four_step_loops',lambda r:(r[0], paths(r,4)&sum(1 << (i*(r[0]+1)) for i in range(r[0])))),
    Task(2,'rel','general','edges_with_return_path',lambda r:(r[0],r[1]&transpose(r[0],paths(r,2)))),
    Task(2,'nat','general','half_square_plus_three_n',lambda n:(n*n+3*n)//2),
    Task(2,'list','general','distinct_reverse',lambda a:tuple(dict.fromkeys(a))[::-1]),
    Task(2,'rel','representation','best_node',best_node,'node'),
    Task(3,'rel','growth','four_or_six_steps',lambda r:(r[0],paths(r,4)|paths(r,6))),
    Task(3,'rel','general','exclusive_converse',lambda r:(r[0],transpose(*r)^r[1])),
    Task(3,'nat','general','square_plus_double_plus_four',lambda n:n*n+2*n+4),
    Task(3,'list','general','first_twice_then_rest',lambda a:a[:1]+a),
    Task(3,'rel','representation','pointer_adjacent',adjacent,'pointer'),
)


def shared_edges(value):
    n, bits = value
    answer = 0
    for u in range(n):
        for v in range(n):
            if any(bits & (1 << (w*n+u)) and bits & (1 << (w*n+v)) for w in range(n)):
                answer |= bits & (1 << (u*n+v))
    return answer


def random_values(domain, seed, count, large=False):
    rng = Random(seed)
    if domain == 'rel':
        return [relation(rng, rng.choice((4,5,6) if large else (2,3))) for _ in range(count)]
    if domain == 'nat':
        return [rng.randrange(256, 100000) if large else rng.randrange(0, 80) for _ in range(count)]
    return [tuple(rng.randrange(4) for _ in range(rng.randrange(8,21) if large else rng.randrange(0,9)))
            for _ in range(count)]


def relation(rng, n):
    p = rng.choice((0.15,0.35,0.60,0.85))
    return n, sum(1 << b for b in range(n*n) if rng.random() < p)


def initial(task):
    seed = f'EVAL1-independent-2026-12-13/{task.generation}/{task.name}/fit'
    values = list(dict.fromkeys(random_values(task.domain, seed, 256)))[:16]
    assert len(values) == 16
    if task.form == 'pointer':
        values = [(value, i % value[0]) for i,value in enumerate(values)]
    return [(x, task.function(x)) for x in values]


def hidden(task, excluded):
    if task.domain == 'rel':
        small = [(n,m) for n in range(1,4) for m in range(1 << (n*n))]
    elif task.domain == 'nat':
        small = list(range(256))
    else:
        small = [a for n in range(5) for a in product(range(4),repeat=n)]
    large = random_values(task.domain, f'EVAL1-independent-2026-12-13/{task.name}/hidden', 64, large=True)
    return [value for value in dict.fromkeys([*small,*large]) if value not in excluded]


def public_pool(task):
    return list(dict.fromkeys(random_values(task.domain, f'EVAL1-independent-{task.name}/queries',96)))
