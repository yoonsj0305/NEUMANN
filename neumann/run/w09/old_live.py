"""0.8.1 as it was, given the same life and the same laboratory as 0.9: it asks, it sleeps every eight systems"""
import sys,os,json,time,shutil,warnings; warnings.filterwarnings("ignore"); H="/tmp/lab/f081b"; sys.path[:0]=[H,H+"/test"]
import others,life; from neumann import Neumann,spoken
out=sys.argv[1]; os.makedirs(out,exist_ok=True); n=Neumann(out); P=others.load("life"); t0=time.process_time(); L=[]
for i,p in enumerate(P):
    q=time.process_time()
    try: A,asked=n.explore(life.lab_(p,.01),p["U"][0],[f"u{j+1}" for j in range(p["d"])],frm=p["id"],proof=True); L.append(dict(id=p["id"],off=others.right(p,spoken(A)),law=all(x.law for x in A.values()),cpu=time.process_time()-q,asked=len(asked)))
    except Exception as x: L.append(dict(id=p["id"],off=9.,law=False,cpu=time.process_time()-q,asked=4,broke=repr(x)[:100]))
    print(i,L[-1],flush=True)
    if i%8==7:
        try: n.sleep(sec=20.,most=60.)
        except Exception as x: print("sleep broke",repr(x)[:200],flush=True)
n.save(); json.dump(dict(cpu=time.process_time()-t0,L=L),open(out+"/life.json","w"),default=float); print("understood",len(n.store.facts.get("sayings",[])),"right",sum(l["law"] and l["off"]<.03 for l in L),"sure",sum(l["law"] for l in L),round(time.process_time()-t0))
