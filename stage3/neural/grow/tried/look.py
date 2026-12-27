import sys,os; sys.path.insert(0,os.getcwd()); WL=[int(a) for a in sys.argv[1:]]
from engine import *
for w in WL:
    b=json.load(open(f"{S_}/results/LOOP2/B_list_latent_w{w}.json")); C,hid=G.make_world(b["seed"],"latent"); po=b["posed"]
    print(w,"hidden laws",hid)
    for k,i in enumerate(po): print("  ",k,C[i][2])
