"""The five used list worlds as a learner sees them: answers to the FIRST smallest questions, and which problems the base solved. No hidden law is written out.  python3 worlds5.py <folder>"""
import sys,os,json
from peel import *
D=sys.argv[1]; os.makedirs(D,exist_ok=True); P=Peeler()
for w in range(1,6):
    b=json.load(open(f"{S_}/results/LOOP2/B_list_latent_w{w}.json")); C,hid=G.make_world(b["seed"],"latent"); X=P.S.X[:FIRST]; d=P.world([[G.safe(C[i][2],x,hid) for x in X] for i in b["posed"]],w)
    np.savez(f"{D}/w{w}.npz",pf=d["pf"],row=d["row"].astype(np.uint16),ent=d["ent"].astype(np.uint16),place=d["place"],glob=d["glob"],own=d["own"].astype(np.uint8),pairs=d["pairs"].astype(np.uint16),free=np.array([str(i) not in b["solved"] for i in b["posed"]]),table=d["table"]); json.dump([list(v) for v in d["vals"]],open(f"{D}/w{w}_vals.json","w")); print(w,len(d["own"]),flush=True)
