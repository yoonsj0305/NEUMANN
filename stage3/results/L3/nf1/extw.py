"""fresh external groups: linked OEIS sequences never used in this project. extw.py <seed> <out>"""
import sys,json,os; S=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),"../../..")); sys.path.insert(0,S); import l3pc_sepdata as Q, abs_world as W
if not os.path.isdir(Q.SRC): Q.SRC="/tmp/oeischk/oeisdata/seq"
R=((0,70),(71,140),(141,210),(211,300),(301,389)); E,info=W.external(sys.argv[1],R,120,("dev_fit.json","long_fit.json","fit.json"),80); print(info)
L,V=[],[]
for g,P in E.items():
    for i,o in enumerate(P): (L if i<80 else V).append(f"{g} {o['id']} {o['offset']} 0 0 0 "+" ".join(map(str,o["v"])))
for f,X in (("_learn.txt",L),(".txt",V)): open(sys.argv[2]+f,"w").write(f"{len(X)}\n"+"\n".join(X)+"\n")
print(len(L),len(V))
