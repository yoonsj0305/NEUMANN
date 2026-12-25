"""which operations can the rest of the language write? (shelf of 200,000 programs without it), and how many of the 85 used problems need it"""
import sys; sys.path[:0]=[__file__.rsplit("/",1)[0]+"/../loop",__file__.rsplit("/",1)[0]+"/../../arch/discovery"]
from space import *
from window import worlds
WS=[z for z in worlds() if z[0]=="LOOP-2 list"]; G.set_domain("list")
def ops(p,hid,a):
    if p=="x": return a
    if p[0]=="I": ops(hid[p[1]],hid,a); return ops(p[2],hid,a)
    a.add(p[0]); [ops(c,hid,a) for c in p[1:]]; return a
U=[ops(C[i][2],hid,set()) for _,w,C,hid,seed,hs,posed,sb,so in WS for i in posed]
import itertools
Z=[val(int(k)) for k in PL_]
def short(o):
    """shortest writing of o by unary chains of up to 5 of the others, and one binary"""
    want=tuple(G.UNARY[o](z) for z in Z); lev=[("x",tuple(Z))]; seen={lev[0][1]}; allp=list(lev)
    for d in range(1,5):
        new=[]
        for p,v in lev:
            for q in UN:
                if q==o: continue
                y=tuple(G.UNARY[q](t) for t in v)
                if y==want: return d,(q,p)
                if y not in seen: seen.add(y); new.append(((q,p),y))
        for (p,v),(p2,v2) in itertools.product(allp[:60],repeat=2):
            for b in BI:
                y=tuple(G.BINARY[b](s,t) for s,t in zip(v,v2))
                if y==want: return d,(b,p,p2)
                if d==1 and y not in seen: seen.add(y); new.append(((b,p,p2),y))
        lev=new[:20000]; allp+=new
    return None,None
for o in UN: print(o,"in",sum(o in u for u in U),"of",len(U),"problems | the others write it:",short(o),flush=True)
