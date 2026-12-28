"""python3 grow.py <grow 0|1|2> <rounds> <seed>      some thirty measured tables from many fields. the vocabulary at the start: + * / square inverse.  2: people's vocabulary (exp log sin cos tanh sqrt ...), nothing formed: the yardstick"""
from library import *
G,RN,SD=int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]); P=norm(measured()); ops=["sq","inv"] if G<2 else ["sq","inv","exp","log","sin","cos","tanh","sqrt"]; r=np.random.default_rng(SD); say2=lambda q:say(q["e"],["x"] if q["Z"].shape[1]==1 else ["x1","x2"],3); LOG=[]
def pr(*a): print(*a,flush=True)
def rewrite(ops,sec,only=None):
    for q in(P if only is None else only):
        c,f,e=write(q,ops,sec,seeds=[q["e"]] if "e" in q else [],seed=SD)
        if "c" not in q or c<q["c"]-1e-9: q.update(c=c,f=f,e=e)
def show(tag): pr(f"{tag}: all tables {sum(q['c'] for q in P):.1f} nats, {sum(len(q['e'].split()) for q in P)} words; of the {sum(q['ref'] is not None for q in P)} with a reference law",sum(q["ref"] is not None and q["f"]<=1.1*q["ref"] for q in P),"as good")
t0=time.process_time(); rewrite(ops,15.); show("start")
if G==2: rewrite(ops,25.); show("people's vocabulary, longer"); RN=0
for rd in range(RN):
    N=len(TAB) if G else 0; f0=f"F{N}"; best=None; T1=time.process_time(); cand=[]
    # curves shared by two or three tables, many at once
    one=[dict(name=q["name"],Z=q["Z"],T=q["T"],ref=max(q["ref"] or q["f"],q["f"])) for q in P if q["Z"].shape[1]==1 and len(q["T"])>=6]
    if rd and G: one+=[dict(name=q["name"],Z=a[:,None],T=z/np.std(z),ref=max(q["f"],1e-6)*np.var(q["T"])*4) for q in P for a,z in holes(q)] # what is left when the present laws are undone
    pr(f"round {rd+1}: {len(one)} tables and undone parts to look at"); M=64; idx=[r.choice(len(one),3 if i%2 else 2,replace=False) for i in range(M)]; trials=[]
    for i in range(M):
        x=np.zeros((3,48)); y=np.zeros((3,48)); m=np.zeros((3,48))
        for a,j in enumerate(list(idx[i])+([idx[i][0]] if len(idx[i])==2 else [])): q=one[j]; k=np.sort(r.choice(len(q["T"]),min(48,len(q["T"])),replace=False)); z=(q["Z"][k,0]-q["Z"][:,0].mean())/q["Z"][:,0].std(); x[a,:len(k)]=z; y[a,:len(k)]=q["T"][k]-q["T"].mean(); m[a,:len(k)]=1
        trials.append((x,y,m))
    h,(e,lo,hi)=jax.lax.map(lambda a:share(a[0],a[1],a[2],a[3],3000),(jax.random.split(jax.random.PRNGKey(SD*100+rd),M),*[jnp.asarray(np.stack([t[a] for t in trials])) for a in range(3)])); e=np.asarray(e)
    rel=[max(e[i][a]/max(one[j]["ref"],1e-7) for a,j in enumerate(idx[i])) for i in range(M)]; order=[i for i in np.argsort(rel) if len({one[j]['name'] for j in idx[i]})>1][:10]; pr(f"round {rd+1}: {M} shared curves learned ({time.process_time()-T1:.0f} s); best shared:",[("+".join(one[j]["name"] for j in idx[i]),round(float(rel[i]),1)) for i in order[:6]])
    for i in order:
        hi_=jax.tree.map(lambda a:a[i],h["h"]); t=table(hi_,lo[i],hi[i]); src={one[j]["name"] for j in idx[i]}; install(N,t); sv=0; det=[]
        for q in P:
            if q["name"] in src: continue
            c,f,e_=write(q,ops+[f0],2.,seeds=[q["e"]],seed=SD); g=q["c"]-c; sv+=max(0,g-math.log(3)); det.append((round(g,1),q["name"]))
        cand.append((sv,i,t,src)); pr(f"   curve from {'+'.join(sorted(src))}: shortens tables it was not formed from by {sv:.1f} nats", [d for d in sorted(det,reverse=True)[:4] if d[0]>1])
    cand.sort(key=lambda z:-z[0]); sv,i,t,src=cand[0]
    if sv<25: pr("   no curve helps the others enough"); break
    # made exact: each rule that runs along it is tried on all tables; the shortest whole wins, the learned curve itself among them
    opt=[("the learned curve itself",t,30.,None)]; 
    for c in sorted(exacts(t),key=lambda c:c[0]):
        if c[0]<.08: opt.append((c[1]+"   numbers "+np.array2string(np.asarray(c[2][:c[5]]),precision=4)+f"   off the curve by {c[0]:.1e}",exact_table(c,t),1.*c[5],c))
    res=[]
    for nm,tt,pen,c in opt:
        install(N,tt); tot=pen
        for q in P: cc,f,e_=write(q,ops+[f0],3.,seeds=[q["e"]],seed=SD+1); tot+=min(q["c"],cc+.5)
        res.append((tot,nm,tt)); pr(f"      {nm}: all tables {tot:.1f}")
    tot,nm,tt=min(res,key=lambda z:z[0]); install(N,tt); 
    if G: ops.append(f0)
    pr(f"   formed: {f0}: {nm}, from {'+'.join(sorted(src))}"); LOG.append(dict(round=rd+1,op=f0,rule=nm,formed_from=sorted(src),table=[tt[0],tt[1],np.asarray(tt[2])[::10].tolist()]))
    if not G: # the operation explains tables but is not there when the next is looked for
        for q in P: c,f,e_=write(q,ops+[f0],8.,seeds=[q["e"]],seed=SD+2); q["alone"]=min(q.get("alone",1e9),c)
    else: rewrite(ops,10.)
    show(f"after round {rd+1} ({time.process_time()-t0:.0f} s)")
    for q in P: pr(f"      {q['name']:9s} {q['f']/q['ref']:7.2f}  {say2(q)[:150]}")
json.dump(dict(log=LOG,tables=[dict(name=q["name"],c=q["c"],ratio=q["f"]/q["ref"] if q["ref"] else None,f=q["f"],e=q["e"],text=say2(q)) for q in P]),open(f"run/grow_{G}_{SD}.json","w"))
