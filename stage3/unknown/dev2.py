from go import *; MS=machines("h"); import sys
for nm,m in MS[2:7]:
    E=exam(m,nm); t=cpu(); top=use(ct.create_string_buffer(m.b,MSZ),E); print(nm,"kf kb each",[int.from_bytes(m.b[i:i+4],"little") for i in(0,4,8)],"| ceiling with the real one",top,"of",len(E),round(cpu()-t,1),flush=True)
    for cond in((64,8,0,True),(16,8,0,True)):
        for arm in("told","few","win","net"): print("   ",cond,arm,one_run(nm,m,cond,arm,20.,1,E,None),flush=True)
