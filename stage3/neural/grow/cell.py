"""One arm in one used world, from an empty language.  python3 cell.py <arm> <world> <cpu> <out folder> [file of an earlier life whose operations it may start with]
arms: S search with listed materials | E = S and relations and orders formed by striking out | N network | L linear | SN SL EN EL both, the learner takes what the exact part leaves | T the 13 operations of people, nothing formed
endings: -m nothing formed is used again | -h no half explanations | -f a confirmed rule is not factored into smaller ones | -x the search does not get the network's relations | -n<file:R3,...> these operations never enter the language"""
import sys,resource,zlib; from engine import *
H_=os.path.dirname(os.path.abspath(__file__))
def used(w):
    b=json.load(open(f"{S_}/results/LOOP2/B_list_latent_w{w}.json")); seed=b["seed"]; C,hid=G.make_world(seed,"latent"); po=b["posed"]; return World(lambda i,x:G.safe(C[po[i]][2],x,hid),[{k:v for k,v in G.make_task(C[i][2],hid,f"{seed}:{i}").items() if k!="final"} for i in po],w)
def dump(r): return dict(nb1=r.nb1,nb2=r.nb2,side=r.side,rel1=r.rel1.tobytes().hex(),rel2=zlib.compress(r.rel2.tobytes()).hex(),cnt=r.cnt.tobytes().hex(),cls=r.cls.tobytes().hex(),ord=zlib.compress(r.ord.tobytes()).hex(),map=r.map.tolist())
def undump(d):
    u=lambda h:np.frombuffer(h,np.uint8).copy(); f=bytes.fromhex; q=Rule(0,0,[],0,0,np.zeros(4096),np.zeros(4096),np.zeros(65536),np.zeros(4)); q.nb1,q.nb2,q.side=d["nb1"],d["nb2"],d["side"]; q.rel1=u(f(d["rel1"])).reshape(8,256); q.rel2=u(zlib.decompress(f(d["rel2"]))).reshape(4,65536); q.cnt=u(f(d["cnt"])); q.cls=u(f(d["cls"])); q.ord=u(zlib.decompress(f(d["ord"]))); q.map=np.array(d["map"],np.uint8); q._c=None; return q
if __name__=="__main__":
    name,w,T,out=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]),sys.argv[4]; base,*no=name.split("-"); W_=used(w); give(UN if base[0]=="T" else []); S_e=N_e=None
    E_e=None
    if "E" in base: from strike import Former as FE; E_e=FE()
    if "S" in base or "E" in base: from symb import Former as FS; S_e=FS()
    if "N" in base or "L" in base: from learn import Former as FL; k="N" if "N" in base else "L"; N_e=FL("L",250,8,2,100) if k=="L" else FL("N",350,8,4,120)
    start=sys.argv[5] if len(sys.argv)>5 else None; got=[]
    if start: d=json.load(open(start)); [got.append(made(undump(d["rules"][n]))) for n in d["rules"] if n[0]=="R"]
    s=Grow(W_,T,S_e,N_e,E_e,reuse="m" not in no,half="h" not in no,factor="f" not in no,give_back="x" not in no,share=.5 if S_e and not N_e else .4 if S_e else .8,log=lambda *a:print(*a,flush=True))
    for z in no:
        if z[0]=="n": f,ns=z[1:].split(":"); d=json.load(open(f"{H_}/{f}")); s.never|={tuple(undump(d["rules"][n])(x) for x in s.probe) for n in ns.split(",")}
    s.run(); s.stat["memory MB"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024; os.makedirs(out,exist_ok=True); tag=name.replace("/","_").replace(":","_") if len(name)<40 else name[:39].replace("/","_").replace(":","_")
    json.dump(dict(arm=name,world=w,limit=T,start=start,given=got,solved={str(i):repr(p) for i,p in W_.solved.items()},inv=[repr(p) for p in W_.inv],found=s.found,made=s.made,taken=s.taken,rules={n:dump(r) for n,r in list(MADE.items())+list(s.private.items())},stat=s.stat),open(f"{out}/{tag}_w{w}.json","w"),default=int); print(name,w,"solved",len(W_.solved),"of",W_.n,"made",[(m["name"],m["kind"],m["by"][0],m["size"],m["at"]) for m in s.made],s.stat,flush=True)
