"""The designed gate against today's rule, on every record that has several searchers: what is lost, gained, let through, left silent, and the CPU. python3 final.py > final.txt
answer = today's rule and no veto (a neighbour law, an untested branch, or a rival law from another searcher says something else); knowledge = an answer that 4 observations not used to make the law did not refute"""
from judge import *; from rival import times
d='/tmp/raw/'
def go(nm,P,files,main,n):
    L={a:{r['id']:r for r in runfile(P,f)} for a,f in files.items()}; M=list(L[main].values()); T={a:sum(times(f).values()) for a,f in files.items()}
    riv=lambda r:any(r['id'] in L[a] and L[a][r['id']]['p']!=r['p'] for a in L if a!=main); now=lambda r:r['V']>=-10; ans=lambda r:now(r) and not r['N'] and not r['B'] and not riv(r); k4=lambda r:not(r['K'] and r['K']<=4)
    print(f'\n{nm} ({n})  search CPU {T[main]:.0f} s, three more searchers +{sum(T.values())-T[main]:.0f} s, inner checks +{sum(r["cpu"] for r in M):.1f} s')
    for k,f in (('today',now),('today + inner checks N B',lambda r:now(r) and not r['N'] and not r['B']),('answer (with rivals)',ans),('knowledge (4 observations)',lambda r:ans(r) and k4(r)),('4 observations instead of length',k4)):
        a=[r for r in M if f(r)]; g=[r for r in M if r['ok']]; w=[r for r in M if not r['ok']]
        print(f"   {k:32s} right {sum(r['ok'] for r in a):4d} wrong {sum(not r['ok'] for r in a):4d} silent {n-len(a):4d} | right lost {sum(now(r) and not f(r) for r in g):3d} new right {sum(f(r) and not now(r) for r in g):3d} new wrong {sum(f(r) and not now(r) for r in w):3d} wrong stopped {sum(now(r) and not f(r) for r in w):3d}")
P=truth(d+'nf1/ext.txt'); go('external, NF-1',P,{a:d+f'nf1/ext_{a}.txt' for a in('S','N0','I','IJ')},'S',600)
R,TR=absE(); P=truth(d+'ns0/ext_shown.txt'); [P[i].__setitem__('v',P[i]['v'][:16]+TR[i]) for i in P]; go('external, NS-0',P,{a:d+f'ns0/ext{a}.txt' for a in('N','F','L','U')},'N',750)
P=truth(d+'nf1/sealed.txt'); go('made worlds, NF-1',P,{a:d+f'nf1/{a}.txt' for a in('S','N0','S0','Lin')},'S',2880)
