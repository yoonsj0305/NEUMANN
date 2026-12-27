from go import *
pool=machines("h"); random.Random("dev").shuffle(pool); W=[pool[i:i+4] for i in range(0,28,4)]
w=W[int(sys.argv[1])]; M=[m for _,m in w]; cs=strict(M,"dev "+w[0][0],n=int(sys.argv[3])); print([(n,m.b[0],m.b[4],m.b[8]) for n,m in w])
for a in sys.argv[2].split(","):
    print(a); cascade(cs,a,float(sys.argv[4]),float(sys.argv[5]),judge=judge(M),verbose=True)
