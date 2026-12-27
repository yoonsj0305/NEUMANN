import json,os,sys,glob
a,b='/home/claude/failev_run',sys.argv[1]
def clean(x):
    if isinstance(x,dict): return {k:clean(v) for k,v in x.items() if 'cpu' not in k}
    return [clean(v) for v in x] if isinstance(x,list) else x
def load(f): return [json.loads(l) for l in open(f)] if f.endswith('.jsonl') else json.load(open(f))
n=same=bytes_=0; diff=[]
for f in sorted(glob.glob(a+'/learn/*')+glob.glob(a+'/eval/*')):
    r=os.path.relpath(f,a); g=os.path.join(b,r)
    if not os.path.exists(g): diff.append('absent '+r); continue
    n+=1; ok=clean(load(f))==clean(load(g)); same+=ok
    if not ok: diff.append(r)
print('files compared',n,'equal apart from CPU times',same,diff[:10])
