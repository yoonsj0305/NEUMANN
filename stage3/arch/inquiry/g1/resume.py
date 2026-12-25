"""The G1 process was killed for lack of memory (it shared the machine with G0) in world 1, arm S2_200000. No result had been read. This runs ONLY what is missing, with the frozen functions, each in its own process.
  python3 resume.py <out folder> <CPU cap s for all> <CPU s already used>"""
import sys,os,subprocess,resource
H=os.path.dirname(os.path.abspath(__file__)); D,CAP,USED=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]); src=open(H+"/g1.py").read()
a1="for w in range(1,6):"; a2='for a in("D","S1","S2_20000","S2_60000","S2_200000","R"):'; assert src.count(a1)==1 and src.count(a2)==1
used=lambda:USED+sum(getattr(resource.getrusage(resource.RUSAGE_CHILDREN),k) for k in("ru_utime","ru_stime"))
for a in("D","S1","S2_20000","S2_60000","R","S2_200000"):
    for w in range(1,6):
        if os.path.exists(f"{D}/{a}_w{w}.json"): continue
        if used()>CAP: print("cap before",w,a,flush=True); continue
        p=subprocess.run([sys.executable,"-c",src.replace(a1,f"for w in({w},):").replace(a2,f'for a in("{a}",):').replace("os.path.abspath(__file__)",repr(H+"/g1.py")).replace("os.makedirs(D);",""),D,str(CAP)],capture_output=True,text=True); print(p.stdout.strip().split("\n")[0],"code",p.returncode,p.stderr[-200:],"| used",round(used()),flush=True)
print("END")
