from go import *; MS=machines("h"); import sys; part=int(sys.argv[1])
for nm,m in MS[13+part*3:16+part*3]:
    E=exam(m,nm); print(nm,[int.from_bytes(m.b[i:i+4],"little") for i in(0,4,8)],"ceiling",use(ct.create_string_buffer(m.b,MSZ),E)[0],flush=True)
    for n,q in((32,3),(64,3)):
        o=[]
        for arm in("told","few","win","net"):
            z=one_run(nm,m,(n,q,0,True),arm,25.,1,E,None); o.append((arm,z["right"],"=" if z["same"] else ".",z.get("first"),z["explained"],z["cpu"]))
        print("  ",(n,q),o,flush=True)
