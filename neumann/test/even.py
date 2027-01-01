"""Where does living become cheaper than starting anew each time? python3 test/even.py <folder>: compute spent up to the i-th system of a life, sleep included, beside the compute of an always empty head on the very same systems"""
import sys,os,json,re,numpy as np; F=sys.argv[1]; e={r["id"]:r for r in json.load(open(f"{F}/r/life_none.json"))["R"]}
for k in("S0","S1","S2","S3","S4","W0","W1","W2"):
    a=[];b=[];ra=rb=0
    for l in open(f"{F}/{k}.txt"):
        m=re.match(r"\d+ (\{.*\})",l)
        if m: r=eval(m[1],{"inf":9.,"nan":9.}); a.append(r["cpu"]); b.append(e[r["id"]]["cpu"]); ra+=r["off"]<.03; rb+=e[r["id"]]["off"]<.03
        m=re.search(r"slept \{'cpu': ([\d.]+)",l)
        if m: a[-1]+=float(m[1])
    A,B=np.cumsum(a),np.cumsum(b); ahead=np.flatnonzero(A>B); print(k,"lived",round(A[-1]),"always empty",round(B[-1]),"solved",ra,rb,"| at 32, 64, 96, 128, 157:",[(round(A[i-1]),round(B[i-1])) for i in(32,64,96,128,157)],"cheaper for good from",int(ahead[-1])+2 if len(ahead) and ahead[-1]<len(A)-1 else ("the start" if not len(ahead) else "never"))
