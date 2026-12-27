"""If the parts were only placed one after another (recorded answers, no run). python3 order.py > order.txt"""
import json,glob,tarfile,gzip,collections
tf=tarfile.open('../results/L3/abs/runs.tar.gz'); E={}
for w in('E1','E2','E3','E4','E5'):
    for r in json.load(tf.extractfile(f'runs/eval_{w}.json'))[0]['rows']: E[r['id']]=r
J=json.load(open('../mid1/seq_engine.json')); T={}
for f in glob.glob('../mid1/run1/seqG.*.txt'):
    for l in open(f): r=json.loads(l); T[r['id']]=r
st=lambda i:'right' if J[i]['right'] else 'silent' if E[i]['p'][3] is None else 'wrong'
c=collections.Counter((st(i),{1:'right',0:'wrong'}.get(T[i]['v'],'silent')) for i in T); print('152 used sequences (engine, table)',dict(c)); s=[i for i in T if st(i)=='silent']; print('engine first, table only where it is silent: +right',sum(T[i]['v']==1 for i in s),'+wrong',sum(T[i]['v']==0 for i in s),'| table CPU there',round(sum(T[i]['cpu'] for i in s)),'s | table mean CPU per sequence',round(sum(r['cpu'] for r in T.values())/len(T),2))
# leaves -> supplied columns of up to two operations: the raw count of combinations when a row carries d observed numbers (10 constants, 7 binary and 5 unary operations)
def count(d): a=d+10; b=7*a*a+5*a; return b+14*a*b+5*b
print('combinations up to two operations when a row carries d numbers:',{d:f'{count(d):.1e}' for d in(1,3,10,30,100,1000)},'| times d=1',{d:round(count(d)/count(1)) for d in(10,100,1000)})
