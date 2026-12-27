"""the pure network: v0 writer trained on whole laws only; it writes the W most likely laws for a problem and the first that fits the 16 shown terms is the answer. No search, no library.
  python3 pure.py train <cpu> <file>   |   python3 pure.py run <file> <W> <fit dir> <out> <world>..."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'v0'))
import write as Q, json, time, pickle
if sys.argv[1]=='train': Q.set_lib([]); p=Q.init(0,15); p,c,n,l=Q.train(p,float(sys.argv[2]),11,1,2,7,15); pickle.dump({'p':Q.jax.tree.map(Q.np.asarray,p),'cpu':c,'loss':l},open(sys.argv[3],'wb')); print('trained',c,l)
else:
    f,W,d,out=sys.argv[2:6]; m=pickle.load(open(f,'rb')); Q.set_lib([]); import solve as Z
    for w in sys.argv[6:]:
        D=json.load(open(f'{d}/{w}_fit.json'))['eval']; A=[]; c0=time.process_time()
        for o in D:
            best=None
            R=Z.readings(o)[:2]; rows=Q.np.array([[(off+j,g[j-1],g[j-2],g[j-3],g[j]) for j in range(3,16-k)]+[(off+15-k,g[14-k],g[13-k],g[12-k],g[15-k])]*k for k,off,g in R])
            for (k,off,g),b in zip(R,Q.beam(m['p'],rows,15,int(W),[],whole=True)):
                for s,t in b:
                    p=Z.predict(o,k,Q.toterm(t,[]))
                    if p is not None:
                        if best is None or s>best[0]: best=(s,p)
                        break
            A.append({'id':o['id'],'p':best and best[1]})
        json.dump({'arms':{'pure':{'eval':A,'eval cpu':time.process_time()-c0,'library':[]}}},open(f'{out}/{w}.json','w')); print(w,flush=True)
