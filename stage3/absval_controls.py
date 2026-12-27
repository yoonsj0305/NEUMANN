"""Post-hoc recomposition of the sealed ABS test (records only; the engine is not changed and no learning or evaluation is run again).
Separates  search order (S: short rules nobody learned, tried first)  /  reuse of known laws (M: rules of the learner's own answers, substituted)
/  abstraction (A: ABS concepts, T: Stitch) by stacking:  N -> S -> SM -> SMA or SMT.   All costs in CPU-s equivalents, tests of rules included.
  python3 absval_controls.py <folder with the extracted results/L3/abs/runs.tar.gz: .../runs> <output json>        (in stage3/, PYTHONHASHSEED=0)"""
import ast, collections, gzip, json, math, os, random, statistics as st, sys
R0=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,R0); os.chdir(R0)
import l3pc_fast as FF, l3pc_sep_test as T
FF.install()
from nsub import run as R
from nsub.solve import ops
from nsub.apply import ev
from abs_lang import Lang
from abs_run import tup
K=json.load(open('results/L3/phaseB/ar58/calibration.json'))['k_cpu_per_application']
fit=json.load(gzip.open('results/L3/abs/fit.json.gz')); tru=json.load(gzip.open('results/L3/abs/truth.json.gz')); D=os.path.join(sys.argv[1],'')
BUD=(20,10,3,1); NS=(10,20,40,80); G={k:[g for g in sorted(fit,key=lambda g:(g[0],int(g[1:]))) if g[0]==k] for k in 'WUE'}
def parse(s,lang=None):
    d=0
    while s.startswith('R[r1 + '): s=s[7:-1]; d+=1
    t=ast.literal_eval(s[2:-1]) if s[2] in "('\"" else s[2:-1]
    if lang is not None: t=lang.expand(t)
    return d,t
def build(d,t):
    r=('T',t)
    for _ in range(d): r=('R',r)
    return r
def fits(rule,tab,ctx):
    ns=sorted(tab)
    if rule[0]=='T':
        xs=[n for n in ns if n-3 in tab]
        if len(xs)<5: return None
        for n in xs:
            if ev(rule[1],{'x':n,'r1':tab[n-1],'r2':tab[n-2],'r3':tab[n-3]},ctx)!=tab[n]: return None
        return ('T',rule[1],None)
    r={n:tab[n]-tab[n-1] for n in ns if n-1 in tab}; ctx.apps[0]+=len(r)
    if min(r.values())<0: return None
    s=fits(rule[1],r,ctx); return None if s is None else ('R','r1',None,(r,s))
def test(rule,o):
    tab=T.table(o); ctx=T.context('C2c',1); s=fits(build(*rule),tab,ctx); a=ctx.apps[0]
    if s is None: return None,a
    f=R.build_fn(tab,s,{},ctx); return [f(n) for n in o['judged_idx']],a
def short(o,k=2):
    best=None; ctx=T.context('C2c',1); tab=T.table(o)
    for d in (0,1,2):
        if d:
            ns=sorted(tab); r={i:tab[i]-tab[i-1] for i in ns if i-1 in tab}
            if min(r.values())<0: break
            tab=r
        xs=[n for n in sorted(tab) if n-3 in tab]
        lv={'x':tuple(xs),'r1':tuple(tab[n-1] for n in xs),'r2':tuple(tab[n-2] for n in xs),'r3':tuple(tab[n-3] for n in xs)}
        e=FF.enum_first(lv,tuple(tab[n] for n in xs),ctx,float('inf'),k)
        if e is not None and (best is None or ops(e)+d<best[0]): best=(ops(e)+d,(d,e))
    a=ctx.apps[0]
    if best is None: return None,a
    p,c=test(best[1],o); return p,a+c
def library(L,arm,n):
    """rules of the answers of the first n learning problems, right or wrong, in base operations"""
    out=collections.OrderedDict(); sn=[0]+list(NS)
    for i,t in enumerate(L[arm]['tasks'][:n]):
        if not t['s']: continue
        m=max(x for x in sn if x<=i); lang=Lang([tup(c) for c in L[arm]['snapshots'][str(m)]['concepts']]) if m and arm!='RESET' else None
        out.setdefault(parse(t['s'],lang),i)
    return sorted(out,key=lambda r:(r[0]+ops(r[1]),out[r],repr(r)))
def main():
    res={}; bad=0; nchk=0
    for k in 'WUE':
        for g in G[k]:
            L=json.load(open(D+f'learn_{g}.json')); E={(e['arm'],e['n']):e['rows'] for e in json.load(open(D+f'eval_{g}.json'))}
            J=tru[g]['problems']; P=fit[g]['eval']; LB={o['id']:o for o in fit[g]['learn']}
            for arm in ('RESET','ABS','STITCH'):                              # the reader of rules against the recorded answers
                lib={}
                for i,t in enumerate(L[arm]['tasks']):
                    if t['s']:
                        m=max(x for x in (0,)+NS if x<=i); lang=Lang([tup(c) for c in L[arm]['snapshots'][str(m)]['concepts']]) if m and arm!='RESET' else None
                        nchk+=1; bad+=test(parse(t['s'],lang),LB[t['id']])[0]!=t['p']
            acq={(a,n):L[a]['snapshots'][str(n)]['work']*K+L[a]['snapshots'][str(n)]['learning_cpu'] for a in ('RESET','ABS','STITCH') for n in NS}
            SH={o['id']:short(o) for o in P}; MEM={}
            for a in ('RESET','ABS','STITCH'):
                for n in NS:
                    lib=library(L,a,n)
                    for o in P:
                        c=0; p=None
                        for r in lib:
                            p,x=test(r,o); c+=x
                            if p is not None: break
                        MEM[a,n,o['id']]=(p,c)
            def cell(base,n,s,m):
                """base: rows of the search used last; s: short rules first; m: name of the learner whose rules are substituted (or None)"""
                out=[]
                for i in range(4):
                    ok=[];wr=[];c=0.0;how=collections.Counter()
                    for r in base:
                        q=None;w=0;h='search'
                        if s: q,x=SH[r['id']]; w+=x; h='short'
                        if q is None and m: q,x=MEM[m,n,r['id']]; w+=x; h='law'
                        if q is None: q=r['p'][i]; w+=r['a'][i]; h='search'
                        y=q==J[r['id']]['judged']; ok.append(y); wr.append(q is not None and not y); c+=w*K; how[h,y]+=1
                    out.append({'ok':ok,'wr':wr,'cost':c,'how':{f'{a}|{b}':v for (a,b),v in how.items()}})
                return out
            C={('N',0):cell(E['RESET',0],0,False,None),('S',0):cell(E['RESET',0],0,True,None)}; Q={('N',0):0.0,('S',0):0.0}
            for n in NS:
                for name,rows,s,m,a in (('M',E['RESET',0],False,'RESET','RESET'),('SM',E['RESET',0],True,'RESET','RESET'),('A',E['ABS',n],False,None,'ABS'),('T',E['STITCH',n],False,None,'STITCH'),
                                        ('SMA',E['ABS',n],True,'ABS','ABS'),('SMT',E['STITCH',n],True,'STITCH','STITCH')):
                    C[name,n]=cell(rows,n,s,m); Q[name,n]=acq[a,n]
            res[g]={'cells':{f'{a}|{n}':v for (a,n),v in C.items()},'acq':{f'{a}|{n}':v for (a,n),v in Q.items()},'m':len(P),'summed':[J[o['id']].get('summed') for o in P],'shortest':[J[o['id']].get('shortest') for o in P]}
            print(g,'laws',len(library(L,'RESET',80)),'short',sum(SH[o['id']][0] is not None for o in P),'law hits',sum(MEM['RESET',80,o['id']][0] is not None for o in P),flush=True)
    print('recorded learning answers reproduced by the rule reader:',nchk-bad,'of',nchk)
    json.dump(res,open(sys.argv[2],'w'))
if __name__=='__main__': main()
