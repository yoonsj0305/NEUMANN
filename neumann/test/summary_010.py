from statistics import median
import json,glob,collections
def stats(R,B):
    ok=lambda r:r['off']<.03
    a={r['id']:r for r in R}
    b={r['id']:r for r in B}
    assert len(a)==len(R) and a.keys()==b.keys()
    before={i for i in a if ok(b[i])}
    after={i for i in a if ok(a[i])}
    common=before&after
    ops=[q for r in R for q in r.get('r',[])]
    return dict(right=len(after),gain=len(after-before),loss=len(before-after),
        sure=sum(r['law'] and ok(r) for r in R),wrong=sum(r['law'] and not ok(r) for r in R),
        severe=sum(r['law'] and r['off']>.1 for r in R),errors=sum('error' in r for r in R),
        cpu=sum(r['cpu'] for r in R),old=sum(b[i]['cpu'] for i in common),same=sum(a[i]['cpu'] for i in common),
        reuse=sum(bool(q['parent']) for q in ops),depth=max([q['depth'] for q in ops] or [0]),
        fast=sum(q['fast'] for q in ops),asked=sum(r.get('asked',0) for r in R))
def lines(key):
    return [json.loads(l) for p in sorted(glob.glob('run/w10/'+key+'.jsonl')) for l in open(p)]
def prefix(R,budget):
    count=correct=0
    for r in R:
        budget-=r['cpu']
        if budget<0:break
        count+=1;correct+=r['off']<.03
    return count,correct
def main():
    for key in ('repeat','new','flow4','flow16','noise','repeatprior','ode'):
        allq=lines(key);cold={q['seed']:q['rows'] for q in allq if q['mode']=='cold'}
        groups=collections.defaultdict(list)
        for q in allq:
            m=stats(q['rows'],cold[q['seed']])
            m.update(train=q['tc'],total=q['tc']+q['cpu'],kb=q['bytes']/1024,rss=q['rss']/1024)
            groups[q['mode']+str(q['k'])].append(m)
        print(key,*m)
        for k,G in groups.items():
            print(k,*[round(median(v[j] for v in G),4) for j in m])
            if k.startswith('full') and k[4:] in ('96','157'):print('orders',[(v['right'],v['loss'],v['severe']) for v in G])
        if len(allq)>=21:
            for rival in ['sindy','oracle3']:
                H=[q for q in allq if q['mode']==rival]
                if not H:continue
                S=H[0]; pairs=[]
                for q in allq:
                    if q['mode']=='full' and q['k'] in (96,157):
                        cap=min(q['cpu']+q['tc'],S['cpu'])
                        pairs.append((round(cap,3),prefix(q['rows'],cap-q['tc']+1e-8),prefix(S['rows'],cap+1e-8)))
                print(rival,'budget',pairs)
    A=lines('audit')
    print('audit',stats(A,A),sum(r['off']>.1 for r in A))
    refs=[json.load(open('run/w09/sealed_'+mode+'__20.json'))['R'] for mode in ('none','L_sleep')]
    print('reference',stats(refs[1],refs[0]))
    for key in ('cold','old','warm'):
        R=lines(key+'?');print(key,len(R))
        if len(R)!=92:continue
        R.sort(key=lambda r:[p['id'] for p in refs[0]].index(r['id']))
        B=lines('cold?') if key=='old' else refs[key=='warm']
        print(stats(R,B),'peak',max(r['rss'] for r in R)/1024)
        if key=='old':
            cap=min(sum(r['cpu'] for r in X) for X in (B,R))+1e-8
            print('cap',cap,prefix(R,cap),prefix(B,cap))
if __name__=='__main__':main()
