"""Gates of FAILEV that involve no treatment. python3 fe_gates.py <dir> <world> : one line of facts. <dir> holds the *_fit.json files only.
Learner start run twice; the same with the frozen enumerator; the two halves of the formation rule against the rule itself."""
import sys,json,hashlib
import fe_run as F, abs_enum_wide as E, abs_lang as L
d,w=sys.argv[1:3]; h=lambda x:hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()[:16]; keep=lambda s:{q:v for q,v in s.items() if 'cpu' not in q}
F.start(d,w); a=keep(F.rd(f'{d}/{w}_start.json')); F.start(d,w); b=keep(F.rd(f'{d}/{w}_start.json'))
S=[F.sol(p) for p in a['solutions']]; n2=dict(vars(L)); exec("def select(sols, C, detail=None):\n    S = [s for s in sols if ops(s.t) > 0]; cand = C\n    E = [[s.edges(c) for s in S] for c in C]\n"+F._b,n2)
split=n2['select'](S,F.pool(S)).key==L.form(S).key
F.use(d,w,'S'); u=F.rd(f'{d}/{w}_use_S.json')
import importlib.util
q=importlib.util.spec_from_file_location('frozen_enum',F.S3+'/abs_enum.py'); fz=importlib.util.module_from_spec(q); q.loader.exec_module(fz)
B=L.Lang(F.con(a['library'])); same=n=0
for o in F.rd(f'{d}/{w}_fit.json')['learn'][:80]+F.rd(f'{d}/{w}_fit.json')['eval']:
    fz.MEMO.clear(); x,_=fz.attempt(o,B,1.0); y,_=F.attempt(o,B); n+=1; same+=x==y
print(json.dumps({'world':w,'start twice equal':a==b,'start hash':h(a),'rule split equal':split,'equal to the frozen enumerator':[same,n],'solutions':len(S),'unanswered':len(a['unanswered']),'candidates':len(a['pool']),'use hash':h([(r['id'],r['p'],r['a']) for r in u['eval']])}),flush=True)
