"""Runs the frozen FAILEV order (fe_all.py run <dir>) and stops it at the contract's cap of 6 CPU hours. Nothing in the frozen programs is changed. CPU = user + system time of every process of the
test, finished children included; it is added up across interruptions in <dir>/cpu.json.   python3 watch.py <dir>"""
import json,os,signal,subprocess,sys,time
d=os.path.abspath(sys.argv[1]); os.makedirs(d,exist_ok=True); D=os.path.join(os.path.dirname(os.path.abspath(__file__)),"../failev"); C=f"{d}/cpu.json"; CAP=6*3600; H=os.sysconf("SC_CLK_TCK")
old=json.load(open(C)) if os.path.exists(C) else {"total":0.0,"runs":[]}
def stat(p):
    try: f=open(f"/proc/{p}/stat").read().rsplit(")",1)[1].split(); return int(f[1]),sum(map(int,f[11:15]))/H
    except OSError: return None
def tree(root):
    S={int(p):stat(p) for p in os.listdir("/proc") if p.isdigit()}; S={p:s for p,s in S.items() if s}; T={root}; ch=True
    while ch: n={p for p,s in S.items() if s[0] in T and p not in T}; T|=n; ch=bool(n)
    return sum(S[p][1] for p in T if p in S),T
log=open(f"{d}/out.log","a"); t0=time.time(); p=subprocess.Popen([sys.executable,"fe_all.py","run",d],cwd=D,env=dict(os.environ,PYTHONHASHSEED="0"),stdout=log,stderr=log); run={"start":time.strftime("%F %T"),"cpu":0.0}; old["runs"].append(run)
while True:
    c,T=tree(p.pid); run["cpu"]=max(run["cpu"],c); total=old["total"]+run["cpu"]; json.dump({**old,"now":total,"wall":time.time()-t0},open(C+".part","w")); os.replace(C+".part",C)
    if p.poll() is not None: break
    if total>CAP:
        for q in T:
            try: os.kill(q,signal.SIGKILL)
            except OSError: pass
        run["stopped"]="cap of 6 CPU hours"; break
    time.sleep(5)
run["end"]=time.strftime("%F %T"); run["exit"]=p.poll(); old["total"]+=run["cpu"]; json.dump({**old,"now":old["total"]},open(C,"w"),indent=1); print(json.dumps(old,indent=1))
