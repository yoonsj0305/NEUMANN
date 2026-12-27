"""FAILEV: the verdict (FAILEV_CONTRACT.md, sections 6, 7, 10, 11). Opens the answers.
python3 judge.py stop <O>                 section 6, without answers
python3 judge.py verdict <O> <answers>    writes <O>/verdict.json"""
import sys,json,os,random
W=os.environ.get('FAILEV_WORLDS','H1 H2 H3 H4 H5 L1 L2 L4 L5 L6').split(); K=1.9994661710079816e-07; OD=sys.argv[2]
g=lambda k,w:json.load(open(f'{OD}/{k}_{w}.json'))
if sys.argv[1]=='stop':
    m=[g('retry',w)['m'] for w in W]; r={'m':dict(zip(W,m)),'mean':sum(m)/len(m),'stop':sum(m)/len(m)<4}; json.dump(r,open(f'{OD}/stop.json','w')); print(json.dumps(r)); sys.exit()
AN=sys.argv[3]; T={w:json.load(open(f'{AN}/{w}.json')) for w in W}; EV={w:g('eval',w)['pred'] for w in W}; FO={w:g('form',w) for w in W}
ok=lambda w,a:sum(p==T[w][i] for i,p,_ in EV[w][a]); wrong=lambda w,a:sum(p is not None and p!=T[w][i] for i,p,_ in EV[w][a]); n=lambda w:len(EV[w]['S'])
def ci(d,seed):
    r=random.Random('FAILEV|'+seed); m=sorted(sum(r.choice(d) for _ in d)/len(d) for _ in range(10000)); return [m[249],m[9749]]
def cmp(a,b,ws,seed):
    d=[100*(ok(w,a(w) if callable(a) else a)-ok(w,b))/n(w) for w in ws]; return {'per world':dict(zip(ws,d)),'mean':sum(d)/len(d),'ci':ci(d,seed),'positive':sum(x>0 for x in d)}
ls=[w for w in W if 'Q' in EV[w]]; hs=[w for w in W if w not in ls]; fx=lambda w:'F cut' if 'F cut' in EV[w] else 'F'
k1=cmp('F','S',W,'K1'); k1l=cmp('F','S',ls,'K1L'); k1h=cmp('F','S',hs,'K1H') if hs else None; k2=cmp(fx,'X',W,'K2'); q=cmp('F','Q',ls,'K3Q'); p=cmp('F','P',ls,'K3P')
K1=k1['mean']>=4 and k1['ci'][0]>0 and k1['positive']>=8 and k1l['mean']>0 and k1l['positive']>=4; K2=k2['ci'][0]>0; K3=all(x['ci'][0]>0 and x['positive']>=4 for x in (q,p))
D=json.load(open(os.environ['FAILEV_GATE'])) if os.environ.get('FAILEV_GATE') else None
gate={w:(len(g('state',w)['S']),len(g('state',w)['U']),len(g('state',w)['C']),len(g('state',w)['B']),ok(w,'S')) for w in W}; gates=D is None or all(list(gate[w])==D[w] for w in W)
cost={k:{'nominal s':sum(g(k,w).get('work',g(k,w).get('work run',0)) for w in W if os.path.exists(f'{OD}/{k}_{w}.json'))*K,'cpu s':sum(g(k,w)['cpu'] for w in W if os.path.exists(f'{OD}/{k}_{w}.json')),'attempts':sum(g(k,w).get('attempts',0) for w in W if os.path.exists(f'{OD}/{k}_{w}.json'))} for k in ('state','retry','again','other','success','longer','form','eval')}
tot=[sum(c[x] for c in cost.values()) for x in ('nominal s','cpu s')]; over=tot[0]>3_000_000 or tot[1]>6*3600
half=[w for w in W if len(g('other',w)['R'])<g('other',w)['m']/2]; unmeasured=len(half)>=3 and K1 and K3 and not K2
v='미정' if not gates or over or unmeasured else '생존' if K1 and K2 and K3 else '기각'
arms=['S','F','X','F cut','Q','P','F list','longer']; ref={a:cmp(a,'S',[w for w in W if a in EV[w]],'ref'+a) for a in arms[1:] if any(a in EV[w] for w in W)}
R={'verdict':v,'K1':K1,'K2':K2,'K3':K3,'gates':gates,'gate values':gate,'K1 F-S':k1,'K1 L only':k1l,'K1 H only':k1h,'K2 F-X':k2,'K3 F-Q':q,'K3 F-P':p,'X short of half':half,'solved':{a:{w:ok(w,a) for w in W if a in EV[w]} for a in arms},'wrong':{a:{w:wrong(w,a) for w in W if a in EV[w]} for a in arms},'added':{w:FO[w]['added'] for w in W},'concepts':{w:{a:len(c) for a,c in FO[w]['libs'].items()} for w in W},'against S (description)':ref,'cost':cost,'cost total':tot,'over the ceiling':over}
json.dump(R,open(f'{OD}/verdict.json','w'),ensure_ascii=False,indent=1)
if os.environ.get('FAILEV_DRY'): print('judge ran; result not shown')
else: print(json.dumps({k:R[k] for k in ('verdict','K1','K2','K3','gates','K1 F-S','K1 L only','K1 H only','K2 F-X','K3 F-Q','K3 F-P','cost total')},ensure_ascii=False,indent=1))
