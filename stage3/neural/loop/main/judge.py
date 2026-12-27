"""Only after every run is written. Right = the same answer as the hidden problem on: the base's own 20 last inputs, 300 lists of length 10-20, 100 of 30-60, 100 of 100-200 (no limit on length).  python3 judge.py <folder> <worlds>"""
import sys,os,json,random,itertools; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+"/../../.."); import loop2 as G,ast; G.set_domain("list"); D=sys.argv[1]; K=[int(x) for x in sys.argv[2].split(",")]; TREE=lambda p:"x" if p in("x","'x'") else ast.literal_eval(p)
r=random.Random("main judge"); L=lambda n,a,b:[tuple(r.randrange(4) for _ in range(r.randint(a,b))) for _ in range(n)]; SETS=[("10-20",L(300,10,20)),("30-60",L(100,30,60)),("100-200",L(100,100,200))]; ARMS=["K","S","P","L-f","N-f","P-g"]; out={}; base={}
def right(C,hid,seed,c,p,inv):
    bad=[n for n,X in SETS if any(G.run(p,x,inv)!=G.run(C[c][2],x,hid) for x in X)]; fin=all(G.safe(p,x,inv)==y for x,y in G.make_task(C[c][2],hid,f"{seed}:{c}")["final"]); return fin,bad
for k in K:
    b=json.load(open(f"{D}/B_w{k}.json")); C,hid=G.make_world(b["seed"],"latent"); po=b["posed"]; memo={}
    for a in ARMS:
        f=f"{D}/{a}_w{k}.json"
        if not os.path.exists(f): continue
        x=json.load(open(f)); inv=[TREE(p) for p in x["inv"]]; good=[];loose=[];wrong=[]
        for i,p in x["solved"].items(): fin,bad=right(C,hid,b["seed"],po[int(i)],TREE(p),inv); (good if fin and not bad else wrong).append(int(i)); fin and loose.append(int(i)); (not fin or bad) and print("  wrong: world",k,"arm",a,"problem",i,"by the base" if int(i) in x["start"] else "new","final ok" if fin else "final wrong",bad)
        st=set(x["start"]); base[k]=sorted(st&set(good)); out.setdefault(a,{})[k]=dict(right=len(good),new=len(set(good)-st),wrong_new=len(set(wrong)-st),lost=len([i for i in st if i not in good and i in base[k]]),missing=len([i for i in st if str(i) not in x["solved"]]),cpu=x["stat"]["cpu"],ids=sorted(good),how=[f_["how"] for f_ in x["found"]])
def p_(d):
    """exact one-sided sign-flip test on the worlds' differences"""
    s=sum(d); return sum(sum(q*z for q,z in zip(e,d))>=s for e in itertools.product((1,-1),repeat=len(d)))/2**len(d)
print("base right",sum(map(len,base.values())),[len(base[k]) for k in K],"of",17*len(K),"| base CPU",round(sum(json.load(open(f"{D}/B_w{k}.json"))["cpu"] for k in K)))
for a,z in out.items(): h=[u for v in z.values() for u in v["how"]]; print(f"{a:4s} right {sum(v['right'] for v in z.values())} {[z[k]['right'] for k in K if k in z]} new wrong {sum(v['wrong_new'] for v in z.values())} base answers missing {sum(v['missing'] for v in z.values())} | { {u:h.count(u) for u in sorted(set(h))} } CPU {sum(v['cpu'] for v in z.values()):.0f}")
for a,b_ in(("P","S"),("P","K"),("S","K"),("L-f","P"),("N-f","P"),("N-f","L-f"),("P","P-g")):
    if a in out and b_ in out and set(out[a])==set(out[b_]): d=[out[a][k]["right"]-out[b_][k]["right"] for k in K]; print(a,"-",b_,sum(d),d,"p %.4f"%p_(d))
json.dump(out,open(D+"/judged.json","w"))
