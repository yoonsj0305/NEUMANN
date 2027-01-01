from summary_010 import *
C=lines('cold?')
L=lines('long?')
W=lines('warm?')
assert len(C)==len(L)==len(W)==92
print('20s untrained',stats(L,L))
print('20s lived',stats(W,L))
print('20s losses',[r['id'] for r in L if r['off']<.03 and r['id'] not in {q['id'] for q in W if q['off']<.03}])
for i in range(5):
    P=lines('active'+str(i))
    assert len(P)==249
    H,R=P[:157],P[157:]
    assert [r['id'] for r in H]==[r['id'] for q in lines('ode') if q['seed']==i and q['mode']=='full' and q['k']==157 for r in q['train']]
    assert len({r['id'] for r in H+R})==249
    m=stats(R,C)
    print(i,'training',round(sum(r['cpu'] for r in H),3),'sleep',round(sum(r.get('sleep',0) for r in H),3),'peak MiB',max(r['rss'] for r in P)/1024,'store KiB',[r['kb'] for r in H if 'kb' in r],'total',sum(r['cpu'] for r in P),'train errors',sum('error' in r for r in H),m)
    cold={r['id']:r for r in C}
    guarded=[r if r['law'] else cold[r['id']] for r in R]
    print('posthoc fallback',stats(guarded,C)['right'],'total',sum(r['cpu'] for r in P)+sum(cold[r['id']]['cpu'] for r in R if not r['law']))
