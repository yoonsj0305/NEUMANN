"""python3 learn.py frame|net|both <seed> <rounds> : play on small wholes, learn which acts lead somewhere, play again with what was learned"""
import sys,time,json; from invent import *
kind,seed,rounds=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); rng=np.random.default_rng(seed); t0=time.process_time()
mk={"frame":[small_frame],"net":[lambda r:small_net(r,1.),lambda r:small_net(r,1.852)],"both":[small_frame,lambda r:small_net(r,1.),lambda r:small_net(r,1.852)]}[kind]
def play(taste,n,sec,r,learn):
    out=[]
    for i in range(n):
        W=mk[i%len(mk)](r); D=begin(W)
        if D is None: continue
        b=rebuild(D,taste,r,sec,learn=learn); out.append((D.price,b.price,b.tries,b.false,(b.z==0).mean()))
    return np.array(out)
def exam(taste,sec=1.): return play(taste,16,sec,np.random.default_rng(99),None) # the same small wholes for everybody, never used for learning
data=[]; T=None; base=exam(None); print(f"blind: price left {np.exp(np.log(base[:,1]/base[:,0]).mean()):.4f}",flush=True); H_=[]
for k in range(rounds):
    n0=len(data); o=play(T,36,1.5,rng,data); T=Taste() if T is None else T; T.learn(data[-20000:],seed); x=exam(T); q=np.log(x[:,1]/base[:,1]); H_.append(float(np.exp(q.mean())))
    print(f"round {k+1}: {len(data)-n0} lessons, picks the needed act first {T.right:.2f}; on unseen small wholes price against blind {np.exp(q.mean()):.4f} (better in {(q<-1e-4).sum()}, worse in {(q>1e-4).sum()} of {len(q)}), cpu {time.process_time()-t0:.0f}",flush=True)
T.save(f"{H}/run/taste_{kind}_{seed}.npz"); json.dump(dict(cpu=time.process_time()-t0,against_blind=H_,lessons=len(data)),open(f"{H}/run/taste_{kind}_{seed}.json","w"))
