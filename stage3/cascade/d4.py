from go import *
def agree(f,m,n=300):
    r=random.Random(5); a=u=0
    for _ in range(n): x=lst(r,3,9); z=f(x); a+=z==m(x); u+=z is None
    return a,u
if __name__=="__main__":
    pool=machines("h"); random.Random("dev").shuffle(pool); W=[pool[i:i+4] for i in range(0,28,4)]
    for wi,arm in((0,"few"),(0,"net"),(1,"net")):
        w=W[wi]; M=[m for _,m in w]; cs=strict(M,"dev "+w[0][0]); R=cascade(cs,arm,60,20)
        for i,r in enumerate(R):
            if r["ok"]: print(wi,arm,"F%d"%(i+1),r["score"],r["explained"],"agrees/undecided of 300 with each hidden",[agree(Mc(r["machine"]),m) for m in M],bytes.fromhex(r["machine"])[0:9:4].hex(),{n:r["needs"].count(n) for n in set(r["needs"])})
        n=L.nform_(); t=ct.create_string_buffer(300)
        for i in range(len(cs)):
            if L.done_(i): L.how_(i,t,300)
            if i<14: print("   ",say(cs[i]["p"]),"=>",t.value.decode() if L.done_(i) else "-")
