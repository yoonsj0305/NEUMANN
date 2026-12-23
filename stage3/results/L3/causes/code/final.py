"""All numbers of the report, from out/*.json and the public ABS records only."""
import json,glob,sys,collections as C,random
sys.path.insert(0,'/home/claude/d4/stage3'); import abs_lang as L
X={s:[json.load(open(f)) for f in sorted(glob.glob(f'out/{s}[0-9].json'))] for s in 'HL'}
for s in 'HL':
    R=[r for x in X[s] for r in x['rows']]; F=[r for r in R if r['abs']!='V']; n=len(F); c=C.Counter()
    for r in F:
        own=r['own concepts only']=='V'; miss=not all(r['has'])
        c['wrong (observation)' if r['abs']=='W' else 'own concept solves, concept missing' if own and miss else 'own concept solves, concept known' if own else 'own concept does not solve']+=1
    print(s,'worlds',len(X[s]),'problems',len(R),'failures',n,'expressible',sum(r['expressible'] for r in F),dict(c),'| 16x budget solves',sum(r['x16'][0]=='V' for r in F),'16x new wrong',sum(r['x16'][0]=='W' for r in F),'| 16x without concepts',sum(r['none x16'][0]=='V' for r in F),'| concept fixes',sum(r['own concepts only']=='V' for r in F),'both',sum(r['own concepts only']=='V' and r['x16'][0]=='V' for r in F),'neither',sum(r['own concepts only']!='V' and r['x16'][0]!='V' for r in F))
    print('   shown 30 values, among wrong:',C.Counter(r['30 shown'] for r in F if r['abs']=='W'))
    G=[g for x in X[s] for g in x['funnel']]
    for l in (1,2,3): g=[q for q in G if q['layer']==l]; print('   layer',l,'concepts',len(g),'exposed>=2',sum(q['exposed']>=2 for q in g),'solved>=2',sum(q['solved']>=2 for q in g),'visible>=2',sum(q['visible in exposed']>=2 for q in g),'kept',sum(q['kept'] for q in g))
# external
D='/home/claude/d3/stage3/results/L3/abs/'; T=json.load(open(D+'truth.json')); W={r['id']:r for r in json.load(open('out/ext_witness.json'))}; B={r['id']:r for r in json.load(open('out/bE.json'))}; st={}; arms={}
for g in ('E1','E2','E3','E4','E5'):
    for e in json.load(open(f'/home/claude/abs2/runs/runs/eval_{g}.json')):
        for r in e['rows']: arms[e['arm'],e['n'],r['id']]=('U' if r['p'][0] is None else 'V' if r['p'][0]==T[g]['problems'][r['id']]['judged'] else 'W')
ids=[i for (a,n,i) in arms if (a,n)==('RESET',0)]; v=lambda i:arms['RESET',0,i]; F=[i for i in ids if v(i)!='V']
print('E failures',len(F),'wrong',sum(v(i)=='W' for i in F),'witness',sum(W[i]['witness'] is not None for i in F),'solved at 4x',sum(B[i]['4']=='V' for i in F),'16x',sum(B[i]['16']=='V' for i in F),'wrong at 16x',sum(B[i]['16']=='W' for i in F))
print('  16x solves among: with witness',sum(B[i]['16']=='V' for i in F if W[i]['witness']),'/',sum(W[i]['witness'] is not None for i in F),' without',sum(B[i]['16']=='V' for i in F if not W[i]['witness']))
od=lambda i:(lambda d:'none' if d is None else '1-3' if d<=3 else '4-5' if d<=5 else '6-8' if d<=8 else '9+')(W[i]['order']); t=C.Counter((od(i),v(i)=='V') for i in ids); print('  solved by linear order',{o:f"{t[o,True]}/{t[o,True]+t[o,False]}" for o in ('1-3','4-5','6-8','9+','none')})
lw=json.load(open('out/bW.json')); print('  same intervention, known expressible (W): 4x',sum(r['4']=='V' for r in lw),'16x',sum(r['16']=='V' for r in lw),'of',len(lw),'by shortest',{k:(sum(r['16']=='V' for r in lw if r['shortest']==k),sum(r['shortest']==k for r in lw)) for k in (3,4,5)})
gate=[i for i in F if W[i]['witness']]; print('  failures with witness: size',sorted(W[i]['witness']['ops'] for i in gate),'kinds',C.Counter(W[i]['witness']['kind'] for i in gate))
# transfer: do concepts learned outside help or occur
LG=json.load(open('/home/claude/abs2/runs/runs/long.json')); tup=lambda t:t if isinstance(t,str) else tuple(tup(x) for x in t); con=[{'arity':c['arity'],'body':tup(c['body'])} for c in LG['learn']['ABS']['640']['concepts']]
import ext
fit={o['id']:o for g in ('E1','E2','E3','E4','E5') for o in ext.F[g]['eval']}
def occurs(i):
    w=W[i]['witness']; j=w['layer']; y=ext.F and (fit[i]['fit']); 
    for _ in range(j): y=[b-a for a,b in zip(y,y[1:])]
    off=fit[i]['offset']+j; n=range(3,len(y)); s=L.Solution(tup(w['term']),{'x':[off+k for k in n],'r1':[y[k-1] for k in n],'r2':[y[k-2] for k in n],'r3':[y[k-3] for k in n]}); return sum(bool(s.edges(c)) for c in con)
o={i:occurs(i) for i in ids if W[i]['witness']}; print('  concepts of the long stream',len(con),'| witness contains one: solved problems',sum(o[i]>0 for i in o if v(i)=='V'),'/',sum(v(i)=='V' for i in o),'failed',sum(o[i]>0 for i in o if v(i)!='V'),'/',sum(v(i)!='V' for i in o))
P={(q['arm'],q['n'],q['group']):q['rows'] for q in LG['panels']}; a={r['id']:r['p'][0]==T[g]['problems'][r['id']]['judged'] for (m,n,g),rows in P.items() if m=='ABS' and n==640 for r in rows}
print('  long stream concepts: newly solved',[i for i in F if a[i]],'lost',sum(v(i)=='V' and not a[i] for i in ids)); print('  of the newly solved, solved by 16x budget without concepts',sum(B[i]['16']=='V' for i in F if a[i]))
print('  concepts of the synthetic worlds on E (OTHER): solved',sum(arms['OTHER',80,i]=='V' for i in ids),'RESET',sum(v(i)=='V' for i in ids),'newly',sum(arms['OTHER',80,i]=='V'!=v(i) for i in F))
# exclusive partition of the external failures
wr={i for i in F if v(i)=='W'}; wi={i for i in F if W[i]['witness']}; b16={i for i in F if B[i]['16']=='V'}; rest=[i for i in F if i not in wr|wi|b16]
print('PARTITION external: wrong',len(wr),'| expressible (witness or solved by budget)',len((wi|b16)-wr),'of these solved by 16x',len(b16-wr),'| neither',len(rest),'| overlap wrong and expressible',len(wr&(wi|b16)))
print('  neither: linear order',C.Counter(od(i) for i in rest),'wrong only at 16x',sum(B[i]['16']=='W' for i in rest))
cl=json.load(open('out/ext_class.json')); print('  neither by description',C.Counter(cl[i] for i in rest).most_common())
r16=len([i for i in F if not W[i]['witness'] and B[i]['16']=='V'])/len([i for i in F if not W[i]['witness']]); s16=sum(r['16']=='V' for r in lw)/len(lw); print('  recovery without witness',round(r16,4),'known expressible',round(s16,3),'ratio',round(r16/s16,3))
k,n=sum(B[i]['16']=='V' for i in F),len(F); import math
def wilson(k,n): p=k/n; z=1.96; d=1+z*z/n; c=p+z*z/2/n; h=z*math.sqrt(p*(1-p)/n+z*z/4/n/n); return round((c-h)/d*100,1),round((c+h)/d*100,1)
print('  16x recovery external',wilson(k,n),'synthetic',wilson(sum(r['16']=='V' for r in lw),len(lw)))
