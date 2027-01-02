import json,sys,math,numpy as np
F="/tmp/lab/w12/F/r/"; L=lambda n:{r["id"].replace("eng ",""):r for r in json.load(open(F+n+".json"))["R"]}
a=L(sys.argv[1])
for n in sys.argv[2:]:
    b=L(n); I=[i for i in a if i in b]; p=sum(a[i]["ok"] and not b[i]["ok"] for i in I); q=sum(b[i]["ok"] and not a[i]["ok"] for i in I); m=p+q; P=min(1,2*sum(math.comb(m,k) for k in range(0,min(p,q)+1))/2**m) if m else 1
    both=[i for i in I if a[i]["ok"] and b[i]["ok"]]; ca=sum(a[i]["cpu"] for i in both); cb=sum(b[i]["cpu"] for i in both)
    print(f"{sys.argv[1]} {sum(a[i]['ok'] for i in I)}/{len(I)} near {sum(a[i]['near'] for i in I)} cpu {sum(a[i]['cpu'] for i in I):.0f} | {n} {sum(b[i]['ok'] for i in I)} near {sum(b[i]['near'] for i in I)} cpu {sum(b[i]['cpu'] for i in I):.0f} | only first {p}, only second {q}, p={P:.3g} | both right {len(both)}: {ca:.0f} vs {cb:.0f} CPU s, median ratio {np.median([b[i]['cpu']/max(a[i]['cpu'],.01) for i in both]):.1f}")
