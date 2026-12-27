from go import *; L.rounds__.restype=ct.c_double; MS=machines("h"); import sys; part=int(sys.argv[1]); Q=[(16,2),(16,3),(16,4),(64,2),(64,3),(32,4)]
for nm,m in MS[7+part*3:10+part*3]:
    E=exam(m,nm); print(nm,[int.from_bytes(m.b[i:i+4],"little") for i in(0,4,8)],"ceiling",use(ct.create_string_buffer(m.b,MSZ),E)[0],flush=True)
    for n,q in Q:
        o=[]
        for arm in("told","few","win","net"):
            z=one_run(nm,m,(n,q,0,True),arm,24.,1,E,None); o.append((arm,z["right"],"=" if z["same"] else ".",z["explained"],z["cpu"])); 
        print("  ",(n,q),o,"rounds",L.rounds__(),flush=True)
