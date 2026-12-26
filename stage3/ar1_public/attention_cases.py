# Copied verbatim from Codex research/codex-architecture-evidence-20261209 @6a767fd9 (public EVAL1 materials; AR1 uses them for regression and cause diagnosis only).
"""Fixed evaluator-only functions and observations for a new three-generation assay."""

from dataclasses import dataclass
from itertools import product
from random import Random


def nat1(x):
    return x*x + 2*x


def nat2(x):
    return 3*nat1(x) + x


def nat3(x):
    return nat2(x)**2 + x + 1


def seq1(x):
    return tuple((a+1)%4 for a in x[::-1][1::2])


def seq2(x):
    return seq1(x)[1:] + x[:1]


def seq3(x):
    return seq2(x)[::-1] + x[-1:]


def reach_two_from_pointer(arg):
    (n,bits), start = arg
    return tuple(v for v in range(n) if any(bits>>(start*n+k)&1 and bits>>(k*n+v)&1 for k in range(n)))


def max_indegree(arg):
    n,bits = arg
    return max(range(n),key=lambda v:(sum(bits>>(i*n+v)&1 for i in range(n)),v))


@dataclass(frozen=True)
class Task:
    name: str
    domain: str
    generation: int
    track: str
    function: object
    witness: object = None
    parent: object = None
    form: str = 'regular'


TASKS = (
    Task('numeric_root','nat',1,'chain',nat1,('add',('sq','x'),('dbl','x'))),
    Task('sequence_root','list',1,'chain',seq1,('odds',('rev',('inc','x')))),
    Task('numeric_alternate','nat',1,'acquisition',lambda x:2*(x+1)**2,('dbl',('sq',('inc','x')))),
    Task('sequence_alternate','list',1,'acquisition',lambda x:x[-1:]+x[::2],('cat',('last','x'),('evens','x'))),
    Task('numeric_composition','nat',2,'chain',nat2,('add',('dbl','r'),('add','r','u')),nat1),
    Task('sequence_composition','list',2,'chain',seq2,('cat',('tail','r'),('head','u')),seq1),
    Task('numeric_scale','nat',2,'acquisition',lambda x:8*x*x,('dbl',('sq',('dbl','x')))),
    Task('sequence_multiplicity','list',2,'acquisition',lambda x:tuple(sorted(v for v in x[1:] for _ in (0,1))),
         ('sort',('dup',('tail','x')))),
    Task('numeric_nested','nat',3,'chain',nat3,('inc',('add',('sq','r'),'u')),nat2),
    Task('sequence_nested','list',3,'chain',seq3,('cat',('rev','r'),('last','u')),seq2),
    Task('two_step_nodes','rel',3,'boundary',reach_two_from_pointer,form='pointer'),
    Task('max_indegree_node','rel',3,'boundary',max_indegree,form='node'),
)


def all_inputs(task,purpose):
    rng = Random(f'EVAL1-attention-2026-12-13/{task.name}/{purpose}')
    if task.domain=='nat':
        if purpose=='hidden':
            items = [*range(200),*(rng.randrange(200,512) for _ in range(96))]
        else:
            items = [0,1,2,*(rng.randrange(3,140) for _ in range(200))]
    elif task.domain=='list':
        items = [*(xs for n in range(5) for xs in product(range(4),repeat=n))] if purpose=='hidden' else [(),(0,),(2,3)]
        items.extend(tuple(rng.randrange(4) for _ in range(rng.randrange(4,21))) for _ in range(200))
    else:
        items = [(n,rng.getrandbits(n*n)) for n in (2,3,4,5) for _ in range(24)]
        if task.form=='pointer':
            items = [(rel,rng.randrange(rel[0])) for rel in items]
    return list(dict.fromkeys(items))


def initial(task):
    return [(x,task.function(x)) for x in all_inputs(task,'fit')[:16]]


def hidden(task,excluded):
    return [x for x in all_inputs(task,'hidden') if x not in excluded]
