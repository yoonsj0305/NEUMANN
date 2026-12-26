"""One arm in one world.  python3 cell.py <arm> <world> <cpu> <out folder> [file of an earlier life whose operations it may start with]
worlds: 1..5 the five used ones, no human operation given | h1.. worlds with hidden operations outside the human language (worlds.py), the 13 human operations given
arms: T human operations, nothing formed | E the loop of grow/ (rules only) | D this loop: E and carried, bridge, shared, again | DN DL: what the exact part leaves goes to the network / the linear learner
arms of prune/: P this loop without restarts and with statements about its own operations | TP the same, human operations given, forming too | T_ see below
endings: -i the search begins again whenever the language grows | -e no statements | -z as many steps put off, but at random | -f nothing is put off because it follows from others | -c no carried form | -b no unseen middles | -u no shared unknowns | -r solved problems are not explained again | -m nothing formed is used again | -n<file:R3,...> these operations never enter the language"""
import sys,resource,zlib; from engine import *; import scan as SC
H_=os.path.dirname(os.path.abspath(__file__))
def used(w):
    b=json.load(open(f"{S_}/results/LOOP2/B_list_latent_w{w}.json")); seed=b["seed"]; C,hid=G.make_world(seed,"latent"); po=b["posed"]; return World(lambda i,x:G.safe(C[po[i]][2],x,hid),[{k:v for k,v in G.make_task(C[i][2],hid,f"{seed}:{i}").items() if k!="final"} for i in po],w)
def dump(r):
    if isinstance(r,Scan): return SC.dump(r)
    return dict(nb1=r.nb1,nb2=r.nb2,side=r.side,rel1=r.rel1.tobytes().hex(),rel2=zlib.compress(r.rel2.tobytes()).hex(),cnt=r.cnt.tobytes().hex(),cls=r.cls.tobytes().hex(),ord=zlib.compress(r.ord.tobytes()).hex(),map=r.map.tolist())
def undump(d):
    if "machine" in d: return SC.undump(d)
    u=lambda h:np.frombuffer(h,np.uint8).copy(); f=bytes.fromhex; q=Rule(0,0,[],0,0,np.zeros(4096),np.zeros(4096),np.zeros(65536),np.zeros(4)); q.nb1,q.nb2,q.side=d["nb1"],d["nb2"],d["side"]; q.rel1=u(f(d["rel1"])).reshape(8,256); q.rel2=u(zlib.decompress(f(d["rel2"]))).reshape(4,65536); q.cnt=u(f(d["cnt"])); q.cls=u(f(d["cls"])); q.ord=u(zlib.decompress(f(d["ord"]))); q.map=np.array(d["map"],np.uint8); q._c=None; return q
if __name__=="__main__":
    name,w,T,out=sys.argv[1],sys.argv[2],float(sys.argv[3]),sys.argv[4]; base,*no=name.split("-"); has=lambda z:z in no
    if w.isdigit(): W_=used(int(w)); give(UN if base[0]=="T" else [])
    else: from worlds import world; W_=world(w); give(UN if w[0]=="h" or base[0]=="T" else [])
    P_="P" in base; D_=P_ or "D" in base; from axioms import Axioms; ax=None if has("e") or not P_ else Axioms(shuffle=has("z")); S_e=E_e=N_e=C_e=None
    if D_ or "E" in base: from strike import Former as FE; from symb import Former as FS; E_e=FE(); S_e=FS()
    if D_ and not has("c"): C_e=Exact()
    if "N" in base or "L" in base: from carry import Learner; N_e=Learner("N" if "N" in base else "L")
    start=sys.argv[5] if len(sys.argv)>5 else None; got=[]
    if start: d=json.load(open(start)); [got.append(made(undump(d["rules"][n]))) for n in d["rules"] if n[0]=="R" and n not in d.get("dead",[])]
    s=Grow(W_,T,S_e,N_e,E_e,keep=P_ and not has("i"),axioms=ax,follow=not has("f"),carry=C_e,bridge=D_ and not has("b"),shared=D_ and not has("u"),again=D_ and not has("r"),reuse=not has("m"),share=.5 if not N_e else .4,log=lambda *a:print(*a,flush=True))
    for z in no:
        if z[0]=="n" and ":" in z: f,ns=z[1:].split(":"); d=json.load(open(f"{H_}/{f}")); s.never|={tuple(undump(d["rules"][n])(x) for x in s.probe) for n in ns.split(",")}
    s.run(); s.stat["memory MB"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024; os.makedirs(out,exist_ok=True); tag=name.split(":")[0].replace("/","_") if ":" in name else name
    json.dump(dict(arm=name,world=w,limit=T,start=start,given=got,solved={str(i):repr(p) for i,p in W_.solved.items()},inv=[repr(p) for p in W_.inv],found=s.found,made=s.made,trial=s.trial,axioms=s.ax.show() if s.ax else None,joint=s.joint,undecided=s.rival,dead=sorted(s.dead),rules={n:dump(r) for n,r in list(MADE.items())+list(s.private.items())},stat=s.stat),open(f"{out}/{tag}_w{w}.json","w"),default=int); print(name,w,"solved",len(W_.solved),"of",W_.n,"made",[(m["name"],m["kind"],m["by"][:3],m["size"],m["at"]) for m in s.made],s.stat,flush=True)
