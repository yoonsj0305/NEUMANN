"""Already-used external sequences (evaluation problems of ABS E: all that the engine got right and 60 others by hash, all 30 terms at most 10^6) as list problems: input = the positions, answer = the terms.
One shown example (16 terms), one judged (30 terms). Also writes what the frozen sequence engine C-4 answered within 20 s-equivalents. python3 seqdata.py"""
import json,gzip,tarfile,hashlib
A='../results/L3/abs/'; T=json.load(gzip.open(A+'truth.json.gz')); F=json.load(gzip.open(A+'fit.json.gz')); tf=tarfile.open(A+'runs.tar.gz'); P=[]; ok={}
for w in('E1','E2','E3','E4','E5'):
    ev=json.load(tf.extractfile(f'runs/eval_{w}.json')); r={x['id']:x for x in ev[0]['rows']}
    fit={p['id']:p for k in F[w] if isinstance(F[w][k],list) for p in F[w][k]}
    for i,x in r.items():
        j=T[w]['problems'][i]['judged']; q=fit[i]
        if max(q['fit']+j)<=10**6 and min(q['fit']+j)>=0: P.append((i,q['offset'],q['fit'],j)); ok[i]=dict(right=x['p'][3]==j,law=x['s'])
P.sort(key=lambda p:hashlib.sha256(('mid1'+p[0]).encode()).hexdigest()); print(len(P),'qualify; engine right on',sum(ok[p[0]]['right'] for p in P),'; first 100: engine right on',sum(ok[p[0]]['right'] for p in P[:100]))
P=[p for p in P if ok[p[0]]['right']]+[p for p in P if not ok[p[0]]['right']][:60]; print('taken: all the engine got right, and the first 60 of the others:',len(P))
with open('seq.txt','w') as f:
    for i,o,a,j in P: x=[o+k for k in range(30)]; print(i,2,file=f); print(16,*x[:16],16,*a,file=f); print(30,*x,30,*(a+j),file=f)
json.dump({p[0]:ok[p[0]] for p in P},open('seq_engine.json','w'))
