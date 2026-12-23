import json,collections,sys,statistics as st
sys.path.insert(0,'../extfail')
from paths import *
d=json.load(__import__('gzip').open('linear.json.gz','rt')); R=d['results']; t=json.load(open(L3+'sep/sep_truth.json')); J={}; R20=set()
for s in t:
    for o in t[s]: J[o['id']]=o['judged']
    for r in json.load(open(SEP_RUNS+f'{s}.json'))['runs']:
        if r['arm']=='RESET-5' and r['factor']==1: R20|={x['id'] for x in r['tasks'] if x['p']==J[x['id']]}
from solved import RES
for name,ids,done in (('ABS',d['abs'],RES),('separation',d['sep'],R20)):
    for lab,I in (('all',ids),('unsolved at 20 s',[a for a in ids if a not in done])):
        c=collections.Counter(); sz=[]; sc=[]
        for a in I:
            r=R[a]; cl='closed' in r and r['closed'][1]>=min(20,r['closed'][2]); ca='cascade' in r
            k='not a linear law after all' if 'not_integral' in r else 'closed form in x (today, no aid)' if cl else 'columns at the same n (today, unobserved columns)' if ca else 'proved: no affine columns with 3 lags' if r['proof'] else 'open: some column would be negative'
            c[k]+=1
            if cl: sz.append(r['closed'][0])
            if ca: sc.append(r['cascade'][1])
            c['  also written with composed references']+= bool(r.get('address'))
        print(name,lab,len(I),dict(c),'| operations closed: median',st.median(sz) if sz else None,'min',min(sz or [0]),'| cascade: median',st.median(sc) if sc else None,'min',min(sc or [0]),'| composed references: median',st.median([R[a]['address'][0] for a in I if R[a].get('address')]))
        k=[R[a]['cascade'][1] for a in I if 'cascade' in R[a]]; print('   written as columns at the same n, whichever other form exists:',len(k),'with at most 6 operations in all columns together',sum(x<=6 for x in k))
