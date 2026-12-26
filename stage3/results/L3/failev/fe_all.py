"""The one order in which FAILEV is run (results/L3/FAILEV_CONTRACT.md, section 11). Not to be started before the run is approved.
  python3 fe_all.py plan  <dir>     print the steps, run nothing
  python3 fe_all.py check <dir>     hashes, worlds and the learner's start only; stops before any treatment
  python3 fe_all.py run   <dir>     run them, two at a time; finished files are kept, so a broken-off run continues
The truth files stay in <dir>/eval until every learner step is finished; the learner's folder <dir>/learn holds the shown terms only."""
import sys,os,json,shutil,subprocess,hashlib,time
from concurrent.futures import ThreadPoolExecutor
D=os.path.dirname(os.path.abspath(__file__)); from fe_score import ALL,LW,OTHER
mode,d=sys.argv[1:3]; d=os.path.abspath(d); V,W=f'{d}/eval',f'{d}/learn'; env=dict(os.environ,PYTHONHASHSEED='0'); dry=mode=='plan'; assert mode in ('plan','check','run')
def step(jobs,width=2):
    def one(j):
        done,*c=j
        if dry: return print('  '+' '.join(c))
        if done and os.path.exists(done): return
        t=time.time(); p=subprocess.run([sys.executable]+c,cwd=D,env=env,capture_output=True,text=True)
        with open(f'{d}/log.jsonl','a') as g: g.write(json.dumps({'cmd':c,'exit':p.returncode,'wall':round(time.time()-t,1),'err':p.stderr[-800:]})+'\n')
        if p.returncode: raise SystemExit(f'stopped: {c}\n{p.stderr[-800:]}')
    with ThreadPoolExecutor(1 if dry else width) as e: list(e.map(one,jobs))
def say(x): print(x,flush=True)
if not dry:
    os.makedirs(V,exist_ok=True); os.makedirs(W,exist_ok=True)
    for l in open(f'{D}/../FAILEV_SHA256SUMS'):
        h,f=l.split(); assert hashlib.sha256(open(f'{D}/../../../{f}','rb').read()).hexdigest()==h,f'{f} is not the frozen one'
G=json.load(open(f'{D}/gates.json')); say('1 worlds'); step([(f'{V}/{w}_truth.json','fe_world.py',w,V) for w in ALL])
if not dry:
    for w in ALL:
        for z in ('fit','truth'): assert hashlib.sha256(open(f'{V}/{w}_{z}.json','rb').read()).hexdigest()==G['worlds'][w][z],f'{w} differs'
        shutil.copy(f'{V}/{w}_fit.json',W)
say('2 start'); step([(f'{W}/{w}_start.json','fe_run.py','start',W,w) for w in ALL])
if not dry:
    for w in ALL:
        s=json.load(open(f'{W}/{w}_start.json')); h=hashlib.sha256(json.dumps({q:v for q,v in s.items() if 'cpu' not in q},sort_keys=True).encode()).hexdigest()[:16]; assert h==G['start'][w],f'{w}: the start differs from the gate'
if mode=='check': print('hashes, worlds and start equal to the frozen ones; no treatment was run'); raise SystemExit(0)
say('3 failed problems of the own world'); step([(None,'fe_run.py','resolve',W,w,w) for w in ALL])
say('4 stage 1')
if dry: print('  fe_score.py gate; mean below 4 -> stop, rejected')
else:
    from fe_score import stage1
    n=stage1(W); say(n)
    if sum(n.values())/len(n)<4:
        R=[json.loads(l) for w in ALL for l in open(f'{W}/{w}_resolve_{w}.jsonl')]; S=[json.load(open(f'{W}/{w}_start.json')) for w in ALL]; from fe_score import k
        json.dump({'stage 1':n,'verdict':'rejected at stage 1','learning s':sum(s['work'] for s in S)*k,'generation s':sum(r['work'] for r in R)*k,'cpu':[sum(s['cpu'] for s in S),sum(r['cpu'] for r in R)]},open(f'{d}/final.json','w'),indent=1); raise SystemExit('stage 1 failed: rejected')
say('5 controls'); step([(None,'fe_run.py','resolve',W,w,OTHER[w]) for w in ALL]); step([(f'{W}/{w}_more.json','fe_run.py','more',W,w,'<number of F>' if dry else str(n[w])) for w in LW])
say('6 comparison without candidates, one at a time (memory)'); step([(f'{W}/{w}_long.json','fe_run.py','long',W,w) for w in ALL],1); step([(None,'fe_run.py','deep',W,w) for w in ALL],1)
say('7 formation once, then the evaluation problems'); step([(f'{W}/{w}_use_{a}.json','fe_run.py','use',W,w,a) for a in ('S','F','X','Splus','Flist','Long') for w in (LW if a=='Splus' else ALL)])
say('8 score')
if dry: print('  truth files copied, fe_score.py final')
else:
    from fe_score import final
    for w in ALL: shutil.copy(f'{V}/{w}_truth.json',W)
    r=final(W); json.dump(r,open(f'{d}/final.json','w'),indent=1); say(json.dumps({x:r[x] for x in ('stage 1','verdict','total computation')},indent=1))
