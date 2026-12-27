"""Written before the official result was seen: what the official run must show if both runs computed the same thing (arms with the same definition only)."""
import json
O='/home/claude/fe/out'; W='H1 H2 H3 H4 H5 L1 L2 L4 L5 L6'.split(); A='/home/claude/fe/answers'; K=1.9994661710079816e-07
r=lambda k,w:json.load(open(f'{O}/{k}_{w}.json')); T={w:json.load(open(f'{A}/{w}.json')) for w in W}; ok=lambda w,a:sum(p==T[w][i] for i,p,_ in r('eval',w)['pred'][a])
name={'S':'S','F':'F','Q':'Splus','F list':'Flist','longer':'Long'}; P={b:{w:ok(w,a) for w in W if a in r('eval',w)['pred']} for a,b in name.items()}
d=[(P['F'][w]-P['S'][w])/1.2 for w in W]; s=[(P['F'][w]-P['Splus'][w])/1.2 for w in W if w[0]=='L']
out={'solved':P,'recovered per world':{w:r('retry',w)['m'] for w in W},'F attempts':sum(r('retry',w)['attempts'] for w in W),'F generation s':sum(r('retry',w)['work'] for w in W)*K,'learning s':sum(r('state',w)['work'] for w in W)*K,'F-S mean':sum(d)/10,'F-S+ mean':sum(s)/5,'K1':False,'K3 (S+ of the official contract = Q here)':'mean +2.67, 4 of 5, interval near its limit: +0.17 here, so its own resampling decides','X':'not predicted: other definition (one foreign world, counts not matched)','verdict':'rejected, because K1 fails'}
json.dump(out,open('prediction.json','w'),indent=1); print(json.dumps({k:v for k,v in out.items() if k!='solved'},indent=0)[:900])
