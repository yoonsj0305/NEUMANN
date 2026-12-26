"""python3 all.py <base> <folder>: five worlds, two at a time; everything is stopped when their CPU reaches LIMIT seconds"""
import sys,os,subprocess,time
base,D=sys.argv[1:3]; LIMIT=10300; HZ=os.sysconf("SC_CLK_TCK"); os.makedirs(D,exist_ok=True); Q=[1,2,3,4,5]; P={}; used={}
def cpu(pid):
    try: f=open(f"/proc/{pid}/stat").read().rsplit(")",1)[1].split(); return (int(f[11])+int(f[12]))/HZ
    except OSError: return None
while Q or P:
    while Q and len(P)<2: k=Q.pop(0); P[k]=subprocess.Popen([sys.executable,os.path.join(os.path.dirname(os.path.abspath(__file__)),"run.py"),"world",base,str(k),f"{D}/w{k}.json"],stderr=open(f"{D}/w{k}.err","w"))
    time.sleep(2)
    for k,p in list(P.items()):
        c=cpu(p.pid)
        if c: used[k]=max(used.get(k,0),c)
        if p.poll() is not None: print("world",k,"exit",p.returncode,"CPU",round(used[k]),flush=True); del P[k]
    if sum(used.values())>LIMIT:
        for p in P.values(): p.kill()
        print("STOPPED at the CPU limit",flush=True); break
print("CPU total",round(sum(used.values())),flush=True)
