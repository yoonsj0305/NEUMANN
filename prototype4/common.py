"""What is known when a table is met: only what the OTHER tables taught. Curves that are the same curve in other words are one family; a family counts for as many phenomena as it can say.  python3 common.py <seed>  -> run/families_<seed>.json"""
import json,glob,os,sys,time; from library import *; H_=os.path.dirname(os.path.abspath(__file__))
def build(seed):
    import data; from compare import hide; from conditions import frame; I=[]; info={}
    for nm in data.T:
        f=f"{H_}/run/cmp_p4_{nm.replace(' ','-')}_60_{seed}.json"
        if not os.path.exists(f): continue
        r=json.load(open(f))["random"]; d=data.T[nm](); a=~hide(d["y"],d["c"],d["G"],seed); sx,_=frame(d["X"][a],d["y"][a]); z=d["X"][a][:,0]/sx[0]; info[nm]=dict(ways=r["ways"],held=r["held"])
        for e,w in r["readings"]:
            if e is not None and w>=.03: I.append((nm,e,(float(z.min()),float(z.max())),w))
    U,M=families(I); json.dump(dict(items=U,same=M.astype(int).tolist(),info=info),open(f"{H_}/run/families_{seed}.json","w")); return U,M
def without(nm,seed):
    """families from the other tables only"""
    z=json.load(open(f"{H_}/run/families_{seed}.json")); U=z["items"]; M=np.array(z["same"],bool); K=[i for i,u in enumerate(U) if u[0]!=nm]; T=sorted({U[i][0] for i in K}); left=set(T); L=Library(); cov=lambda j:{U[i][0] for i in K if M[i,j]}
    while left:
        j=max(K,key=lambda j:(len(cov(j)&left),-len(U[j][1].split()))); c=cov(j)&left
        if not c: break
        L.add(U[j][1],U[j][0]); f=L.curves[shape(LBm(U[j][1]))]; f["on"]=sorted(cov(j)); left-=c; b=master(U[j][1]); w=" ".join("x0 1 * 0 +" if t=="x0" else t for t in b.split())+" 1 * 0 +"; L.add(w,U[j][0]); L.curves[shape(master(w))]["on"]=sorted(cov(j)) # as it is, and free to be made taller, faster, moved, lifted
    for t in T: L.ways[t]=z["info"][t]["ways"]; L.held[t]={k:v[0] for k,v in z["info"][t]["held"].items() if v[1]>=.9}
    return L
LBm=master
if __name__=="__main__":
    t=time.process_time(); U,M=build(int(sys.argv[1])); L=without("",int(sys.argv[1])); print(len(U),"trusted curves of",len({u[0] for u in U}),"tables ->",len(L.curves),f"families ({time.process_time()-t:.0f} s)")
    for f in sorted(L.curves.values(),key=lambda f:-len(f["on"])): print(" ",len(f["on"]),say(f["e"],["x"])[:80],"|",", ".join(f["on"]))
