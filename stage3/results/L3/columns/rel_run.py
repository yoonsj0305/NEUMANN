"""Relations (<=2 operations, at the same n) between every two problems of a stream of the separation test: runs rel.c, writes rel.json."""
import json,subprocess,sys
sys.path.insert(0,'../extfail')
from paths import *
subprocess.run(['gcc','-O3','-march=native','-w','-o','/tmp/rel','rel.c'],check=True)
B=L3; f=json.load(open(B+'sep/sep_fit.json')); t=json.load(open(B+'sep/sep_truth.json')); out={}
for s in f:
    J={o['id']:o['judged'] for o in t[s]}; ok=set()
    for r in json.load(open(SEP_RUNS+f'{s}.json'))['runs']:
        if r['arm'] in('RESET-5','C-4'): ok|={x['id'] for x in r['tasks'] if x['p']==J[x['id']]}
    inp=f"{len(f[s])}\n"+"\n".join(' '.join(map(str,[o['offset']]+[v if v<=10**15 else -1 for v in o['fit']])) for o in f[s])
    q=subprocess.run(['/tmp/rel'],input=inp,capture_output=True,text=True).stdout.split('\n')
    out[s]={'ids':[o['id'] for o in f[s]],'solved':sorted(ok),'rel':[l.split(' ',3) for l in q if l]}
json.dump(out,open('rel.json','w'))
