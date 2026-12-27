from d8 import *
for wi in map(int,sys.argv[1].split(",")):
    w=[pool[(wi*5+i)%28] for i in range(5)]; M=[m for _,m in w]; cs=mixed(M,"mixed "+w[0][0],n=240,sizes=eval(sys.argv[4])); nd=["".join(map(str,c["need"])) for c in cs]; print([n for n,_ in w],"alone:",[nd.count(str(k)) for k in range(5)],"in all:",[sum(str(k) in z for z in nd) for k in range(5)])
    for a in sys.argv[2].split(","): report(wi,M,cs,*a.split(":"),float(sys.argv[3]))
