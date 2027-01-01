from summary_010 import *
from itertools import combinations
for key in ('flow16','ode'):
    print('network only',key,[sum(r['off']<.03 for r in q['rows']) for q in lines('control') if q['task']==key])
print('chain',[r['depth'] for r in lines('chain') if r['step']==4])
for mode in ['cold','full','nonet','reset']:
    for stage in (0,8,32):
        Q=[q for q in lines('stream') if q['mode']==mode and q['k']==stage]
        if Q:print('shift',mode,stage,[sum(r['off']<.03 for r in q['rows']) for q in Q],median(q['cpu']+q['tc'] for q in Q))
order=[r['id'] for r in json.load(open('run/w09/sealed_none__20.json'))['R']]
def get(k):
    R=lines(k+'?')
    assert len(R)==92 and set(r['id'] for r in R)==set(order)
    return sorted(R,key=lambda r:order.index(r['id']))
for a,b in [('old','cold'),('up','cold'),('cold','short'),('old','up')]:
    A=get(a);B=get(b);cap=min(sum(r['cpu'] for r in R) for R in [A,B])+1e-8
    print(a,b,stats(B,A),'cap',round(cap,3),prefix(A,cap),prefix(B,cap))
for k in ['old','up','cold','short','warm']:
    R=get(k)
    print(k,stats(R,R),'peak MiB',max(r['rss'] for r in R)/1024)
for k in ['none','L_sleep']:
    print('historical',k,'->warm',stats(get('warm'),json.load(open('run/w09/sealed_'+k+'__20.json'))['R']))
