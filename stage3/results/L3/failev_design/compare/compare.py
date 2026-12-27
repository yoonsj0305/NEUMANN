"""Official run (learn folder of fe_all.py) against the design chat's run, arm by arm, problem by problem.   python3 compare.py <official learn dir>"""
import sys,json,glob,os
D=sys.argv[1]; O='/home/claude/fe/out'; W='H1 H2 H3 H4 H5 L1 L2 L4 L5 L6'.split(); me=lambda k,w:json.load(open(f'{O}/{k}_{w}.json')); of=lambda n:json.load(open(f'{D}/{n}.json')); body=lambda C:[(c['arity'],json.dumps(c['body'])) for c in C]; K=1.9994661710079816e-07
R={}
def tick(k,b): a=R.setdefault(k,[0,0]); a[0]+=bool(b); a[1]+=1
for w in W:
    s,st=me('state',w),of(f'{w}_start'); tick('start: concepts',body(s['B'])==body(st['library'])); tick('start: candidate list',body(s['C'])==body(st['pool'])); tick('start: unsolved problems',s['U']==[o['id'] for o in st['unanswered']]); tick('start: work',s['work']==st['work'])
    q={r['id']:r for r in me('retry',w)['R']}; L=[json.loads(l) for l in open(f'{D}/{w}_resolve_{w}.jsonl')]; tick('F: work of all trials',me('retry',w)['work']==sum(r['work'] for r in L))
    for r in L: tick('F: recovered or not',(r['best'] is not None)==(r['id'] in q)); r['best'] and r['id'] in q and tick('F: same solution',json.dumps(r['best']['solution']['term'])==json.dumps(q[r['id']]['sol'][0]))
    f,e=me('form',w)['libs'],me('eval',w)['pred']
    for a,b in {'S':'S','F':'F','Q':'Splus','F list':'Flist','longer':'Long'}.items():
        p=f'{D}/{w}_use_{b}.json'
        if a not in f or not os.path.exists(p): continue
        u=json.load(open(p)); tick(f'{b}: concept set',body(f[a])==body(u['library']))
        for x,y in zip(e[a],u['eval']): tick(f'{b}: evaluation answer and work',(x[0],x[1],x[2])==(y['id'],y['p'],y['a']))
for k,v in R.items(): print(f'{k:36s} {v[0]} / {v[1]}','' if v[0]==v[1] else '  <-- differs')
