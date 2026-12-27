"""Discovery and use of concepts on recorded runs (existing functions of the ABS study, nothing new is learned for an engine).
For every evaluation problem with a known law in the language: which learned concepts occur in it by value (Solution.edges, as the learner itself
decides), how much shorter the law becomes, whether the recorded answer used one, and what the best of ALL common parts would have given."""
import json,gzip,sys,os,ast,collections,statistics as st
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from paths import *; R0=STAGE3; sys.path.insert(0,R0); os.chdir(R0)
import abs_lang as L
from abs_run import tup
from nsub import supply
B=R0+'/results/L3/abs/'; RR=ABS_RUNS; fit=json.load(gzip.open(B+'fit.json.gz')); tr=json.load(gzip.open(B+'truth.json.gz'))
def parse(s,lang=None):
    d=0
    while s.startswith('R[r1 + '): s=s[7:-1]; d+=1
    t=ast.literal_eval(s[2:-1]) if s[2] in "('\"" else s[2:-1]
    return d,(lang.expand(t) if lang else t),t
def sol(o,d,t):
    tab={o['offset']+j:v for j,v in enumerate(o['fit'])}
    for _ in range(d): tab={n:tab[n]-tab[n-1] for n in tab if n-1 in tab}
    return L.Solution(t,supply.observed(tab)[2])
def names(t): return set() if isinstance(t,str) and not t.startswith('c') else {t} if isinstance(t,str) else ({t[0]} if t[0].startswith('c') else set()).union(*[names(x) for x in t[1:]])
def common(sols):
    """every part common to at least two own solutions, as form() collects them before choosing"""
    cand,seen={}, {}
    for n_,s in enumerate([s for s in sols if L.ops(s.t)>0]):
        def parts(t):
            if not isinstance(t,str):
                yield t
                for c in t[1:]: yield from parts(c)
        for u in set(parts(s.t)):
            for p in L.patterns(u,s.env,6):
                if L.ops(p)<2: continue
                q=L.PROBE.look(p)
                if q is None: continue
                seen.setdefault(q[0],set()).add(n_)
                if q[0] not in cand or (L.ops(p),repr(p))<(L.ops(cand[q[0]]['body']),repr(cand[q[0]]['body'])): cand[q[0]]={'arity':q[1],'body':p}
    return [c for q,c in cand.items() if len(seen[q])>=2]
if __name__=='__main__':
    tot=collections.defaultdict(collections.Counter); red=collections.defaultdict(list)
    for kind in 'WUE':
        for g in [g for g in fit if g[0]==kind]:
            Lr=json.load(open(RR+f'learn_{g}.json'))['ABS']; ev={(e['arm'],e['n']):{r['id']:r for r in e['rows']} for e in json.load(open(RR+f'eval_{g}.json'))}
            lang=L.Lang([tup(c) for c in Lr['snapshots']['80']['concepts']]); LO={o['id']:o for o in fit[g]['learn']}; own=[]
            for i,t in enumerate(Lr['tasks']):
                if t['s']:
                    m=max(x for x in (0,10,20,40,80) if x<=i); la=L.Lang([tup(c) for c in Lr['snapshots'][str(m)]['concepts']]) if m else L.Lang()
                    d,b,_=parse(t['s'],la); own.append(sol(LO[t['id']],d,b))
            C=common(own); c=tot[kind]; c['concepts']+=len(lang.c); c['common parts found']+=len(C)
            for o in fit[g]['eval']:
                y=tr[g]['problems'][o['id']]['judged']; r0,r1=ev['RESET',0][o['id']],ev['ABS',80][o['id']]; ok0,ok1=r0['p'][0]==y,r1['p'][0]==y
                if kind in 'WU': d=int(tr[g]['problems'][o['id']]['summed']); term=L.__dict__.get('_t',lambda x:x)(json.loads(json.dumps(tr[g]['problems'][o['id']]['term']))); tt=lambda t:t if isinstance(t,str) else tuple(tt(x) for x in t); term=tt(term)
                elif ok0: d,term,_=parse(r0['s'])
                elif ok1: d,term,_=parse(r1['s'],lang)
                else: c['law not known']+=1; continue
                if isinstance(term,str): c['law without operations']+=1; continue
                try: s=sol(o,d,term)
                except Exception as e: c['error']+=1; continue
                c['law known']+=1; z0=s.size([])
                e=[x for q in lang.c for x in s.edges(q)]; z=s.size(e) if e else z0
                ec=[x for q in C for x in s.edges(q)]; zc=s.size(ec) if ec else z0
                fits=z<z0; used=bool(ok1 and r1['s'] and names(parse(r1['s'])[2]))
                k=('solved without' if ok0 else 'not solved without'); 
                c[f'{k}: problems']+=1; c[f'{k}: a learned concept fits']+=fits; c[f'{k}: any common part fits']+=zc<z0; c[f'{k}: a common part fits, no learned one']+=(zc<z0 and not fits)
                if fits: c[f'{k}: fits and solved with ABS']+=ok1; c[f'{k}: fits and the answer uses a concept']+=used; red[kind,k].append((z0,z,zc,r0['a'][0],r1['a'][0]))
                if fits and not ok1: c[f'{k}: fits, still short of a solution, size with concepts {z}']+=1
    for k in tot:
        print('=====',k)
        for a,b in tot[k].items(): print('  ',a,b)
        for q in red:
            if q[0]==k: v=red[q]; print('  ',q[1],'where a concept fits: median size',st.median(x[0] for x in v),'->',st.median(x[1] for x in v),'(all common parts',st.median(x[2] for x in v),') work at 20 s',round(sum(x[4] for x in v)/sum(x[3] for x in v),2))
