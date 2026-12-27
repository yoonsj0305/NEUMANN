import sys; sys.path.insert(0,'/home/claude/neumann/stage3/neural')
from solve import *
net=pickle.load(open(sys.argv[1],'rb')); load(net['p']); d='/home/claude/failev/w'; N={}
import collections; R=collections.defaultdict(lambda:[0,0,0,0.0])
for w in sys.argv[2].split(','):
    st=F.rd(f'{d}/{w}_start.json'); B=F.con(st['library']); V=F.rd(f'{d}/{w}_fit.json')['eval']; T=F.rd(f'{d}/{w}_truth.json')['problems']; set_lib(lib_tokens(B))
    for cfg in [tuple(map(int,c.split(':'))) for c in sys.argv[3].split(',')]:
        for o in V:
            c=time.process_time(); b,m,r=weave_problem(o,B,*cfg); q=R[cfg]; q[3]+=time.process_time()-c; q[2]+=m
            if b: q[0]+=b[0]==T[o['id']]['judged']; q[1]+=b[0]!=T[o['id']]['judged']
n=120*len(sys.argv[2].split(','))
for c,q in sorted(R.items(),key=lambda x:(x[0][3],x[1][3])): print('W,K,M,mode',c,'right',q[0],'wrong',q[1],'of',n,'columns',q[2]//n,'cpu/problem',round(q[3]/n,4),flush=True)
