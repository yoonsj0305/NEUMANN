"""FAILEV: shared by learn.py and evaluate.py. Opening any file under a directory named *answers* stops the program."""
import sys,os,json,time
def _guard(ev,a):
    if ev=='open' and isinstance(a[0],(str,bytes)) and 'answers' in os.fsdecode(a[0]): raise RuntimeError('an answer file was opened')
sys.addaudithook(_guard)
HERE=os.path.dirname(os.path.abspath(__file__)); S3=os.path.abspath(os.path.join(HERE,'../../../..')); sys.path.insert(0,S3)
import inspect
import abs_lang as L, abs_enum_wide as E
tup=lambda t:t if isinstance(t,str) else tuple(tup(c) for c in t)
con=lambda c:{'arity':c['arity'],'body':tup(c['body'])}
lang=lambda C:L.Lang([con(c) for c in C])
bare=lambda C:[{'arity':c['arity'],'body':c['body']} for c in C]
pack=lambda s:[s[0],{k:list(v) for k,v in s[1].items()}]                       # a solution as attempt() returns it
sol=lambda p:L.Solution(tup(p[0]),{k:tuple(v) for k,v in p[1].items()})
# the unchanged rule cut into its two halves (text of abs_lang.form): candidates, and the choice among given candidates
_a,_b=inspect.getsource(L.form).split("    E = [[s.edges(c) for s in S] for c in C]\n"); _n=dict(vars(L))
exec(_a.replace("def form(sols, kmax=6, detail=None):","def pool(sols, kmax=6):")+"    return C\n",_n)
exec("def select(sols, C, detail=None):\n    S = [s for s in sols if ops(s.t) > 0]; cand = C\n    E = [[s.edges(c) for s in S] for c in C]\n"+_b,_n)
pool,select=_n['pool'],_n['select']
def dump(x,p):
    json.dump(x,open(p+'.part','w')); os.replace(p+'.part',p)
