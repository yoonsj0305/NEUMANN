import sys; sys.path.insert(0,'/home/claude/neumann/stage3/neural')
from loop import *
w,mode,K=sys.argv[1],sys.argv[2],int(sys.argv[3]); d='/home/claude/failev/w'; T=json.load(open(f'{d}/{w}_truth.json')); B,C,P,U,V,st=start(d,w); hid={L.PROBE.look(F.tt(h['body']))[0]:l for h,l in zip(T['hidden'],T['layer']) if L.PROBE.look(F.tt(h['body']))}
ev=lambda B:sum(r['p']==T['problems'][r['id']]['judged'] for r in F.panel(V,L.Lang(B))); known={L.PROBE.look(c['body'])[0] for c in B if L.PROBE.look(c['body'])}
c0=time.process_time()
if mode=='net': c=written(Net('/home/claude/nn/part0.pkl'),P,[],512,K,known)
elif mode=='pool': c=[x for x in C if (L.PROBE.look(x['body']) or (0,))[0] not in known][:K]
else:
    set_lib([]); _,t=make(77,400000,3,7,0,7); u,n=np.unique(t,axis=0,return_counts=True); c=[]; s=set(known)
    for j in np.argsort(-n):
        b=toterm([int(x) for x in u[j] if x!=PAD],[]); q=L.PROBE.look(b)
        if q and q[0] not in s: s.add(q[0]); c.append({'arity':q[1],'body':b})
        if len(c)==K: break
c1=time.process_time(); res=test(B,c,U); c2=time.process_time(); log=[]; e0=ev(B); B2,add,now=adopt(B,c,res,P,log); c3=time.process_time()
print(w,mode,'candidates',len(c),'hidden among them',[(hid[L.PROBE.look(x['body'])[0]],i,len(res[i])) for i,x in enumerate(c) if L.PROBE.look(x['body'])[0] in hid],'>=2 new:',sum(len(r)>=2 for r in res),'adopted',len(add),'learn',st and 80-len(U),'->',len(now),'eval',e0,'->',ev(B2),'cpu write/test/adopt',[round(x,1) for x in (c1-c0,c2-c1,c3-c2)],flush=True)
for l in log: print('   ',l)
