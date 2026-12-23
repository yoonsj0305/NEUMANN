"""Budget as an intervention on used data: problems the engine fails at 20 s without knowledge get 4x and 16x the budget. Memory is limited to one worker's store.
python3 ext_budget.py <E|W|U> <n|all> <out>"""
import sys,json,random
K_,N_,OUT=sys.argv[1:4]; sys.argv=['x']; sys.path.insert(0,'/home/claude/d4/stage3')
import abs_enum as E, abs_lang as L
D='/home/claude/d3/stage3/results/L3/abs/'; F=json.load(open(D+'fit.json')); T=json.load(open(D+'truth.json')); J=[]
for g in sorted(k for k in F if k[0]==K_):
    ev={(e['arm'],e['n']):e['rows'] for e in json.load(open(f'/home/claude/abs2/runs/runs/eval_{g}.json'))}; o={x['id']:x for x in F[g]['eval']}
    J+=[(g,o[r['id']]) for r in ev['RESET',0] if r['p'][0]!=T[g]['problems'][r['id']]['judged']]
random.Random(7).shuffle(J); J=J if N_=='all' else J[:int(N_)]; import os,time
out=json.load(open(OUT)) if os.path.exists(OUT) else []; done={q['id'] for q in out}; t0=time.time(); J0=J; J=[j for j in J if j[1]['id'] not in done][int(os.environ.get('PART','0'))::int(os.environ.get('PARTS','1'))]
for i,(g,o) in enumerate(J):
    r={'id':o['id'],'g':g}; t=T[g]['problems'][o['id']]
    for f in (4.0,16.0):
        E.MEMO.clear(); x,_=E.attempt(o,L.Lang(),f); r[str(int(f))]='U' if x['p'] is None else 'V' if x['p']==t['judged'] else 'W'; r['unk'+str(int(f))]=x.get('unk')
    r['shortest']=t.get('shortest'); out.append(r)
    if time.time()-t0>560: break
    if i%50==49: json.dump(out,open(OUT,'w')); print(K_,i+1,sum(q['4']=='V' for q in out),sum(q['16']=='V' for q in out),flush=True)
json.dump(out,open(OUT,'w')); print(K_,len(out),'solved at 4x',sum(q['4']=='V' for q in out),'at 16x',sum(q['16']=='V' for q in out),'wrong 16x',sum(q['16']=='W' for q in out),'stopped',sum(q['unk16'] is not None for q in out),flush=True)
