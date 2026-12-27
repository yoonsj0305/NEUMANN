"""python3 main.py gate | python3 main.py <lane> <of>     20 hidden operations never used in development. Every world writes its own file; a finished one is not run again."""
from go import *; pick=random.Random("twenty").sample(machines("s"),20); OTH=machines("c"); B=25.
def others(nm): return [m for _,m in random.Random("others "+nm).sample(OTH,64)]
PLAN=[((n,3,0,True),a) for n in(64,8,32,16) for a in("net","few","win")]+[((64,3,0,False),a) for a in("net","few")]+[((4,48,0,True),a) for a in("alone","net","few")]+[((16,12,0,True),a) for a in("net","few")]+[((64,3,0,True),"alone")]+[((n,3,.25,True),a) for n in(16,32) for a in("net","few")]+[((64,3,0,True),a+" noguess") for a in("net","few","win")]
if __name__=="__main__":
    if sys.argv[1]=="gate":
        G={}
        for nm,m in pick:
            E=exam(m,nm); G[nm]=dict(shape=[int.from_bytes(m.b[i:i+4],"little") for i in(0,4,8)],ceiling=use(ct.create_string_buffer(m.b,MSZ),E)[0]); 
            for n in(8,16,32,64): z=one_run(nm,m,(n,3,0,True),"told",4.,1,E,None); G[nm][n]=[z["same"],z["right"],z["undone"]]
        json.dump(G,open("run/gate.json","w")); print("ceiling at least 22 of 24:",sum(g["ceiling"]>=22 for g in G.values()),"| surroundings told, the operation formed, of 20:",{n:sum(g[n][0] for g in G.values()) for n in(8,16,32,64)},"| surroundings that can be undone, of 64, median",sorted(g[64][2] for g in G.values())[10]); sys.exit()
    lane,of=int(sys.argv[1]),int(sys.argv[2])
    for w,(nm,m) in enumerate(pick):
        f=f"run/{nm}.json"
        if w%of!=lane or os.path.exists(f): continue
        E=exam(m,nm); R=[]; t=cpu()
        for cond,arm in PLAN:
            a,*o=arm.split(); L.guess_(0 if o else 1); z=one_run(nm,m,cond,a,B,1,E,others(nm)); L.guess_(1); R.append(dict(cond=cond,arm=arm,**z))
        json.dump(dict(world=nm,cpu=round(cpu()-t),rows=R),open(f,"w")); print(nm,round(cpu()-t),flush=True)
