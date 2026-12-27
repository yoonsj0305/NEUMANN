"""Counts for one round. python3 tally.py <dir>. The 84 of MIDQ, the 81 with enough information, the 70 solved before by at least one arm of AR59b, the other 46."""
import json,sys,glob,os
D=sys.argv[1]; M='../results/L3/midq/'; Q=json.load(open(M+'cause.json')); S84=list(Q); S81=[i for i in S84 if i not in('c028','c228','c250')]
A={a:{r['id']:r for r in json.load(open(f'../results/L3/ar59/lruns/eval_{a}.json'))['rows']} for a in('FIX','STD','RES','RES_RETAIN')}
all_=list(A['RES']); S70=[i for i in all_ if any(A[a][i]['verdict']=='VERIFIED' for a in A)]; S46=[i for i in all_ if i not in S84 and i not in S70]
R={}
for f in glob.glob(D+'/*.jsonl'):
    for l in open(f): r=json.loads(l); R.setdefault(os.path.basename(f).split('.')[0] if 'arm' not in r else r['arm']+(os.path.basename(f).split('.')[0][1:] if r['arm']!='X-' else ''),{})[r['id']]=r
def W(d,T):  # whole programs without a cut: several laws are met only together
    o={}
    for i,r in d.items():
        q=dict(r)
        if r['v'] in(0,1) and r.get('laws',0)>1 and r['joint']*4e-9+r['cpu']>T: q['v']=-1; q['cpu']=T
        o[i]=q
    return o
if 'C' in R: R['W (from C)']=W(R['C'],5)
if 'C80' in R: R['W80 (from C80)']=W(R['C80'],80)
E={i:dict(v=1 if r['verdict']=='VERIFIED' else 0 if r['verdict']=='WRONG' else -1,cpu=r['cpu']) for i,r in A['RES'].items()}; R['E (AR59b RES, Python 30 s)']=E
if __name__=='__main__':
    for a in sorted(R):
        d=R[a]; c=lambda s:sum(d[i]['v']==1 for i in s if i in d); n=lambda s:sum(i in d for i in s)
        print(f'{a:28s} of 81: {c(S81):3d}/{n(S81)}  of 70 solved before: {c(S70):3d}/{n(S70)}  other 46: {c(S46):3d}/{n(S46)}  all {c(all_):3d}/{n(all_)}  wrong {sum(r["v"]==0 for r in d.values())}  silent though right {sum(r["v"]==-3 for r in d.values())}  CPU {sum(r["cpu"] for r in d.values()):.0f}')
