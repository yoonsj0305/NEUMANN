"""Scorer of FAILEV (results/L3/FAILEV_CONTRACT.md, section 6). The only program that opens the truth files; the learner side never does.
  python3 fe_score.py gate  <dir>          stage 1: re-solved problems per world (counts only, no truth file opened)
  python3 fe_score.py final <dir> <out>    stage 2: K1-K3, candidate generation, total computation"""
import sys,os,json,random
S3=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..')); sys.path.insert(0,S3)
k=json.load(open(os.path.join(S3,'results/L3/phaseB/ar58/calibration.json')))['k_cpu_per_application']
H=['H1','H2','H3','H4','H5']; LW=['L1','L2','L4','L5','L6']; ALL=H+LW; OTHER={w:g[(i+1)%5] for g in (H,LW) for i,w in enumerate(g)}
rd=lambda f:json.load(open(f)); lines=lambda f:[json.loads(l) for l in open(f)]
def interval(d,B=10000):
    r=random.Random('FAILEV|interval'); m=sorted(sum(r.choices(d,k=len(d)))/len(d) for _ in range(B)); return m[int(.025*B)],m[int(.975*B)-1]
def stage1(d,worlds=ALL):
    n={}
    for w in worlds:
        R=lines(f'{d}/{w}_resolve_{w}.jsonl'); U=rd(f'{d}/{w}_start.json')['unanswered']; assert {r['id'] for r in R}=={o['id'] for o in U},f'{w} not finished'; n[w]=sum(r['best'] is not None for r in R)
    return n
def verdict(D):
    """D: arm -> world -> solved share in percent. Section 6, stage 2"""
    df=lambda a,b,W:[D[a][w]-D[b][w] for w in W]; mean=lambda x:sum(x)/len(x); pos=lambda x:sum(v>0 for v in x)
    a,l,x,s=df('F','S',ALL),df('F','S',LW),df('F','X',ALL),df('F','Splus',LW)
    K1=mean(a)>=4 and interval(a)[0]>0 and pos(a)>=8 and mean(l)>0 and pos(l)>=4; K2=interval(x)[0]>0; K3=interval(s)[0]>0 and pos(s)>=4
    return {'K1':K1,'K2':K2,'K3':K3,'survives':K1 and K2 and K3,'F-S':[mean(a),interval(a),pos(a)],'F-S on H':[mean(df('F','S',H)),pos(df('F','S',H))],'F-S on L':[mean(l),pos(l)],'F-X':[mean(x),interval(x),pos(x)],'F-S+ on L':[mean(s),interval(s),pos(s)]}
def computation(nF,AF,nS,AS):
    """nF, AF: problems solved and total computation of F over the ten worlds. nS, AS: the same for S with its evaluation budget multiplied by 1, 2, 4, 8, 16"""
    if any(nS[f]>=nF and AS[f]<=AF for f in nS): return 'no'
    return 'yes' if max(AS.values())>=AF else 'undecided'
def final(d,worlds=ALL):
    import abs_lang as L
    tt=lambda t:t if isinstance(t,str) else tuple(tt(x) for x in t); raw=lambda c:L.PROBE.raw(tt(c['body'])); T={w:rd(f'{d}/{w}_truth.json') for w in worlds}; out={'stage 1':stage1(d,worlds)}
    good=lambda w,P:sum(r['p']==T[w]['problems'][r['id']]['judged'] for r in P); bad=lambda w,P:sum(r['p'] is not None and r['p']!=T[w]['problems'][r['id']]['judged'] for r in P)
    st={w:rd(f'{d}/{w}_start.json') for w in worlds}; arms={}; D={}
    for a in ('S','F','X','Splus','Flist','Long'):
        W=[w for w in worlds if os.path.exists(f'{d}/{w}_use_{a}.json')]
        if not W: continue
        u={w:rd(f'{d}/{w}_use_{a}.json') for w in W}; D[a]={w:100*good(w,u[w]['eval'])/len(u[w]['eval']) for w in W}; r=arms[a]={}
        for w in W:
            hid={raw(h) for h in T[w]['hidden']}; lack=hid-{raw(c) for c in st[w]['library']}; p0={raw(c) for c in st[w]['pool']}; p1={raw(c) for c in u[w]['pool']}; lib={raw(c) for c in u[w]['library']}; E=u[w]['eval']
            r[w]={'solved':good(w,E),'wrong':bad(w,E),'of':len(E),'added solutions':u[w]['added'],'new candidates':len(p1-p0),'lacked hidden concepts':len(lack),'of these candidates at the start':len(lack&p0),'of these candidates now':len(lack&p1),'of these kept':len(lack&lib),'concepts':len(lib),
              'learning s':st[w]['work']*k,'generation s':u[w]['generation_work']*k,'formation cpu':u[w]['form_cpu'],'use s':sum(q['a'] for q in E)*k,'cpu':{'learning':st[w]['cpu'],'generation':u[w]['generation_cpu'],'use':sum(q['cpu'] for q in E)},'memory stops':sum(q['unk'] is not None for q in E)}
    out['arms']=arms; out['solved %']=D
    # are the kept re-solutions right? (known to the scorer only)
    pr=lambda w,R,src:[sum(r['best']['p']==T[src]['problems'][r['id']]['judged'] for r in R if r['best']),sum(r['best'] is not None for r in R),sum(r['fits'] for r in R),sum(r['trials'] for r in R)]
    out['re-solutions right, kept, fits, trials']={a:{w:pr(w,lines(f'{d}/{w}_resolve_{s(w)}.jsonl'),s(w)) for w in worlds if os.path.exists(f'{d}/{w}_resolve_{s(w)}.jsonl')} for a,s in (('F',lambda w:w),('X',lambda w:OTHER.get(w)))}
    tot=lambda a:sum(v['learning s']+v['generation s']+v['formation cpu']+v['use s'] for v in arms[a].values()); n=lambda a:sum(v['solved'] for v in arms[a].values())
    deep={w:rd(f'{d}/{w}_deep.json') for w in worlds}; nS={1:n('S')}; AS={1:sum(v['learning s']+v['use s'] for v in arms['S'].values())}; us={1:sum(v['use s'] for v in arms['S'].values())}
    for f in (2,4,8,16): nS[f]=sum(good(w,deep[w][str(f)]) for w in worlds); us[f]=sum(q['a'] for w in worlds for q in deep[w][str(f)])*k; AS[f]=us[f]+sum(v['learning s'] for v in arms['S'].values())
    nF,AF=n('F'),tot('F'); gen=sum(v['generation s']+v['formation cpu'] for v in arms['F'].values()); uF=sum(v['use s'] for v in arms['F'].values()); m=sum(v['of'] for v in arms['F'].values()); same=[f for f in nS if nS[f]>=nF]; f0=min(same) if same else None
    save=(us[f0]-uF)/m if f0 else None
    out['total computation']={'F solved':nF,'F total s':AF,'F generation and formation s':gen,'S solved by budget':nS,'S total s by budget':AS,'answer':computation(nF,AF,nS,AS),'s per extra solved problem':gen/(nF-nS[1]) if nF>nS[1] else None,'budget at which S equals F':f0,'saving per later problem s':save,'later problems per world to repay':gen/len(worlds)/save if save and save>0 else None}
    for a in ('X','Splus','Flist','Long'):
        if a in arms: out['total computation'][f'{a} generation s']=sum(v['generation s'] for v in arms[a].values())
    if set(worlds)==set(ALL): out['verdict']=verdict(D)
    return out
def test():
    f=lambda F,X,P:{'S':{w:70 for w in ALL},'F':{w:70+F[i] for i,w in enumerate(ALL)},'X':{w:70+X for w in ALL},'Splus':{w:70+P for w in LW}}
    assert verdict(f([6]*10,1,1))['survives']; assert not verdict(f([3]*10,1,1))['K1']; v=verdict(f([6]*10,6,1)); assert v['K1'] and not v['K2']; v=verdict(f([6]*10,1,6)); assert v['K2'] and not v['K3']
    assert not verdict(f([14]*5+[-1]*5,-3,-3))['K1']; assert not verdict(f([40,0,0,0,0,0,0,0,0,0],0,0))['K1']
    assert computation(10,100,{1:5,16:12},{1:1,16:90})=='no'; assert computation(10,100,{1:5,16:9},{1:1,16:120})=='yes'; assert computation(10,100,{1:5,16:9},{1:1,16:90})=='undecided'; assert computation(10,100,{1:5,16:12},{1:1,16:120})=='yes'
    print('scorer tests pass')
if __name__=='__main__':
    c=sys.argv[1]
    if c=='test': test()
    elif c=='gate': n=stage1(sys.argv[2]); a=sum(n.values())/len(n); print(json.dumps(n),'mean',a,'-> go on' if a>=4 else '-> stop, rejected')
    else: r=final(sys.argv[2]); json.dump(r,open(sys.argv[3],'w'),indent=1); print(json.dumps({x:r.get(x) for x in ('stage 1','verdict','total computation')},indent=1))
