"""One arm in one used world with operations hidden, from nothing.  python3 cell.py <arm> <world> <hidden, joined by +, or 0> <cpu> <out folder>
arms: 0 no forming | T the hidden operations given back (ceiling) | S forming by search | L linear | N network.   ending -b<operation>: a rule that contains this operation is refused, to see what depends on it"""
import sys,resource; name,w,hid_,T,out=sys.argv[1],int(sys.argv[2]),sys.argv[3],float(sys.argv[4]),sys.argv[5]; from engine import *
base,*no=name.split("-"); hs=[] if hid_=="0" else hid_.split("+")
def fresh(w,seed=None):
    b=json.load(open(f"{S_}/results/LOOP2/B_list_latent_w{w}.json")); seed=b["seed"]; C,hid=G.make_world(seed,"latent"); po=b["posed"]; T=[{k:v for k,v in G.make_task(C[i][2],hid,f"{seed}:{i}").items() if k!="final"} for i in po]; rp=random.Random(f"{seed}:probe"); Q=[G.DOM["inp"]["probe"](rp) for _ in range(30)]; real=dict(G.UNARY)
    W_=World(lambda i,x:G.safe(C[po[i]][2],x,hid),T,{},[],Q,w); W_.beh=None; keep(W_,"x"); return W_
W_=fresh(w); hide([] if base=="T" else hs); t0=time.process_time(); F=None
if base=="S": from symb import Former; F=Former()
if base in("L","N"): from learn import Former; F=Former(base,250,8,2,100) if base=="L" else Former(base,350,8,4,120)
s=Loop(W_,Plain(),T,M=500000,former=F,log=lambda *a:print(*a,flush=True)); s.block=next((z[1:] for z in no if z[0]=="b"),None); s.run(); s.stat["memory MB"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024; os.makedirs(out,exist_ok=True)
rule=lambda r:dict(nb1=r.nb1,nb2=r.nb2,side=r.side,rel1=r.rel1.tobytes().hex(),rel2=__import__("zlib").compress(r.rel2.tobytes()).hex(),cnt=r.cnt.tobytes().hex(),cls=r.cls.tobytes().hex(),ord=__import__("zlib").compress(r.ord.tobytes()).hex(),map=r.map.tolist())
json.dump(dict(arm=name,world=w,hidden=hs,limit=T,solved={str(i):repr(p) for i,p in W_.solved.items()},inv=[repr(p) for p in W_.inv],found=s.found,made=s.made,rules={n:rule(r) for n,r in MADE.items()},stat=s.stat),open(f"{out}/{name}_w{w}_{hid_}.json","w"),default=int); print(name,w,hid_,"solved",len(W_.solved),"of",W_.n,"made",[(m["name"],m["kind"],m["size"]) for m in s.made],s.stat,flush=True)
