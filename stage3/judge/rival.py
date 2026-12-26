"""Outside the plan, second description. Does 'another searcher's law fits the same observations and says something else' separate wrong from right, on every record that has several searchers? python3 rival.py > rival.txt
Nothing is run or chosen; the first record (NF-1) suggested it, the others are the check."""
import collections; from judge import *
d='/tmp/raw/'
def times(f): return {l.split()[1]:float(l.split()[3]) for l in open(f)}
def look(nm,P,files,main,n):
    L={a:{r['id']:r for r in runfile(P,f)} for a,f in files.items()}; T={a:times(f) for a,f in files.items()}; M=L[main]; c=collections.Counter(); tab=collections.defaultdict(lambda:[0,0])
    for i,r in M.items():
        o=[L[a][i] for a in L if a!=main and i in L[a]]; riv=any(z['p']!=r['p'] for z in o); no=any(i not in L[a] for a in L if a!=main); v=r['V']>=-10
        k4=not(r['K'] and r['K']<=4)
        for name,ok in (('answers all',1),('V >= -10 (now)',v),('no rival',not riv),('no rival, V >= -10',not riv and v),('checks N B, V >= -10',v and not r['N'] and not r['B']),('4 questions',k4),('4 questions, V >= -10',k4 and v),('4 questions, no rival',k4 and not riv)):
            if ok: tab[name][1-r['ok']]+=1
        c['rival' if riv else 'none',r['ok']]+=1
    print(f'\n{nm} ({n} problems): of the wrong answers {c["rival",False]}/{c["rival",False]+c["none",False]} have a rival, of the right ones {c["rival",True]}/{c["rival",True]+c["none",True]}')
    for k,v in tab.items(): print(f'   {k:24s} right {v[0]:4d} wrong {v[1]:4d}')
    print('   CPU of the main searcher %.0f s, of all %.0f s'%(sum(T[main].values()),sum(sum(t.values()) for t in T.values())))
if __name__=='__main__':
    P=truth(d+'nf1/ext.txt'); look('external, NF-1',P,{a:d+f'nf1/ext_{a}.txt' for a in('S','N0','I','IJ')},'S',600)
    R,TR=absE(); P=truth(d+'ns0/ext_shown.txt'); [P[i].__setitem__('v',P[i]['v'][:16]+TR[i]) for i in P]; look('external, NS-0',P,{a:d+f'ns0/ext{a}.txt' for a in('N','F','L','U')},'N',750)
    P=truth(d+'nf1/sealed.txt'); look('made worlds, NF-1',P,{a:d+f'nf1/{a}.txt' for a in('S','N0','S0','Lin')},'S',2880)
    B=lists(); by=collections.defaultdict(list); [by[r['id']].append(r) for r in B]; c=collections.Counter(); 
    # lists: predictions are not kept in the record of lists(); rebuild them
    D={}
    for l in open('../mid1/d0.txt'):
        z=l.split()
        if z[0][0]=='c': cur=D.setdefault(z[0],[]); continue
        z=list(map(int,z)); n=z[0]; cur.append(z[1:1+n])
    Q=collections.defaultdict(dict); V={}
    for fn in glob.glob('../mid1/run1/*.jsonl'):
        for l in open(fn):
            r=json.loads(l)
            if r['law'] and 'eq(' not in r['law'] and 'gt(' not in r['law'] and r['arm'] in('X','C','N','G','X-'): f=RL.P(r['law']).frame(); Q[r['id']][r['arm']]=(str([rf(f,x) for x in D[r['id']][16:]]),r['v'] in(1,-3))
    for i,q in Q.items():
        for a,(p,ok) in q.items(): V[i,p]=(ok,len({z[0] for z in q.values()})>1)
    print('\nlists: different answers',len(V),'| wrong with a rival',sum(not o and r for o,r in V.values()),'/',sum(not o for o,r in V.values()),'| right with a rival',sum(o and r for o,r in V.values()),'/',sum(o for o,r in V.values()))

