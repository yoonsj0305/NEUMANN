"""All CPU that MID-1 really used, from its raw files, and the old list engine's Python time put on the compiled scale. python3 cpu.py > cpu.txt"""
import json,glob,os,subprocess,re,collections
t=collections.Counter()
for f in glob.glob('../mid1/run1/*')+glob.glob('../mid1/run1/oom/*'):
    if not f.endswith(('.jsonl','.txt')): continue
    for l in open(f):
        try: r=json.loads(l); t[('lost to memory: ' if '/oom/' in f else '')+os.path.basename(f).split('.')[0]]+=r['cpu']
        except Exception: pass
print('recorded CPU s',{k:round(v) for k,v in t.most_common()},'total h',round(sum(t.values())/3600,2))
os.path.exists('/tmp/oldfold') or subprocess.check_call('g++ -O3 -march=native -std=c++17 ../mid1/oldfold.cpp -o /tmp/oldfold 2>/dev/null',shell=True)
py=dict(c074=7.66+.25+.01,c099=8.28+.2+.01,c167=10.81+.27+.01); R=[]
for i,p in py.items():
    open('/tmp/one.id','w').write(i+'\n'); lo,hi=.01,30.
    while hi/lo>1.15:
        m=(lo*hi)**.5; r=json.loads(subprocess.check_output(['/tmp/oldfold','../mid1/d0.txt',str(2*m),'0','1','/tmp/one.id'],text=True))
        # half of the time goes to the first form, which stops early only when complete; the fold gets what is left
        if r['all_F_up_to']>=3: hi=m
        else: lo=m
    R.append(p/hi); print(i,'all folds of 3 operations: Python',round(p,1),'s, compiled at most',round(hi,2),'s, ratio',round(p/hi,1))
k=sorted(R)[1]; E=json.load(open('../results/L3/ar59/lruns/eval_RES.json'))['rows']; e=sum(r['cpu'] for r in E); G={}
for f in glob.glob('../mid1/run1/X.*.jsonl'):
    for l in open(f):
        r=json.loads(l)
        if r['arm']=='X': G[r['id']]=r
ok={r['id']:r for r in E}; g=sum(r['cpu'] for r in G.values()); rest=sum(ok[i]['cpu'] for i in G if G[i]['v']<0)
print('200 tasks. old engine alone: right 60, Python',round(e),'s, about',round(e/k),'s compiled [estimate] | G first, then the old engine: right 124, G',round(g),'s +',round(rest/k),'s [estimate] =',round(g+rest/k),'s')
print('per right answer: old engine',round(e/k/60,2),'s, G alone',round(g/117,2),'s, G then old',round((g+rest/k)/124,2),'s')
