"""Is what was once understood still understood later? python3 test/kept.py <out.json> <scatter> <how many> <early head> <late head>
The systems that the early head has understood (its own list), met again by the early head and by the late one."""
import sys,os,json,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[os.environ.get("NEUMANN",T_+"/.."),T_]
import others; from generations import meet
if __name__=="__main__":
    out,sc,k,a,b=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]),*sys.argv[4:6]; P={p["id"]:p for p in others.load("life")}; I=[z["seen"] for z in json.load(open(a+"/store.json"))["facts"]["sayings"] if z.get("whole") and z["seen"] in P][:k]; O={}
    for h in (a,b): O[h]=[meet((h,P[i],sc)) for i in I]; print(h,len(I),"systems; right",sum(all(x<.03 for x in r["off"]) for r in O[h]),"laws known",sum(sum(r["known"]) for r in O[h]),"known right",sum(k and x<.03 for r in O[h] for k,x in zip(r["known"],r["off"])),"cpu",round(sum(r["cpu"] for r in O[h])),flush=True)
    json.dump(O,open(out,"w"),indent=0)
