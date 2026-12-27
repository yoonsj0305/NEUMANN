"""Outside the plan, after seeing judge.txt; description only, no rule is chosen here. python3 extra.py > extra.txt"""
import json,collections,tarfile,gzip; from judge import *
J=json.load(open('judge.json')); d='/tmp/raw/'
print('1. checks that never cost a right answer? flagged by N or B: right / wrong'); 
for k,R in J.items(): f=[r for r in R if r['N'] or r['B']]; print('  ',k,sum(r['ok'] for r in f),'/',sum(not r['ok'] for r in f),'of',sum(r['ok'] for r in R),'/',sum(not r['ok'] for r in R))
print('2. the same 750 external problems, two engines: answers by number of operations, right/wrong')
P=truth(d+'ns0/ext_shown.txt'); sz={}
for l in open(d+'ns0/extN.txt'): a=l.split(); sz[a[1]]=(nops(parse(a[8]))+int(a[7])) if a[8]!='-' else None
c=collections.defaultdict(lambda:[0,0]); [c[min(sz[r['id']],7)].__setitem__(1-r['ok'],c[min(sz[r['id']],7)][1-r['ok']]+1) for r in J['ns0']]; print('   NS-0',{k:tuple(v) for k,v in sorted(c.items())})
tf=tarfile.open('../results/L3/abs/runs.tar.gz'); s4={}
for w in('E1','E2','E3','E4','E5'):
    for r in json.load(tf.extractfile(f'runs/eval_{w}.json'))[0]['rows']:
        if r['s']: s=r['s']; q=s.count('R['); t=ast.literal_eval(re.search(r'T\[(.*?)\]+$',s).group(1)); s4[r['id']]=nops(t)+q
c=collections.defaultdict(lambda:[0,0])
for r in J['abs']: v=c[min(s4[r['id']],7)]; v[1-r['ok']]+=1
print('   C-4 ',{k:tuple(v) for k,v in sorted(c.items())})
print('3. rival laws: another recorded arm fits the same observations and says something else (external, NF-1)')
P=truth(d+'nf1/ext.txt'); L=collections.defaultdict(list)
for a in('S','N0','I','IJ'):
    for r in runfile(P,d+f'nf1/ext_{a}.txt'): L[r['id']].append((a,tuple(r['p'] or ()),r['ok'],r['V']))
c=collections.Counter()
for i,q in L.items():
    me=[z for z in q if z[0]=='S']
    if me: riv=any(z[1]!=me[0][1] for z in q); c[('rival' if riv else 'all agree' if len(q)>1 else 'alone'),'right' if me[0][2] else 'wrong']+=1
print('  ',dict(c))
print('4. lists: the rule of mid1 (a tie of equally short laws that disagree, or a law not shorter than its evidence -> silent): silenced right / wrong',sum(r['ok'] and r['v']<0 for r in J['lists']),'/',sum((not r['ok']) and r['v']<0 for r in J['lists']),'of',sum(r['ok'] for r in J['lists']),'/',sum(not r['ok'] for r in J['lists']))
print('5. answers kept if k new observations are asked and only refuted laws are dropped (no new search): right / wrong left')
for k,n in(('ext S','NF-1 S'),('ext N0','NF-1 N0'),('ns0','NS-0'),('abs','C-4'),('made','made'),('lists','lists')):
    R=J[k]; g=sum(r['ok'] for r in R); r1=(sum(r['ok'] and r['V']>=-10 for r in R),sum((not r['ok']) and r['V']>=-10 for r in R)); print('  ',n,'no question',(g,len(R)-g),{q:(g,sum((not r['ok']) and not(r['K'] and r['K']<=q) for r in R)) for q in(1,2,4,8)},'| R1 without questions',r1,'| R1 and 4 questions',(r1[0],sum((not r['ok']) and r['V']>=-10 and not(r['K'] and r['K']<=4) for r in R)))
