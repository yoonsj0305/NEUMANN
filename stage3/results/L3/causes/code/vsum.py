import json,glob,sys
for src in 'HL':
    X=[json.load(open(f)) for f in sorted(glob.glob(f'out/v{src}*.json'))]
    if not X: continue
    print('==',src,'worlds',[x['group'] for x in X],'solved: learned',sum(x['solved learned'] for x in X),'learned + all missing',sum(x['learned+all missing'] for x in X),'hidden only',sum(x['hidden only'] for x in X),'| objective learned',round(sum(x['J'] for x in X)),'hidden only',round(sum(x['J hidden only'] for x in X)),'per world',[(round(x['J']),round(x['J hidden only'])) for x in X])
    C=[c for x in X for c in x['concepts'] if not c['kept']]; K=[c for x in X for c in x['concepts'] if c['kept']]
    print('   concepts',len(C)+len(K),'kept',len(K),'by layer',{l:(sum(c['layer']==l for c in K),sum(c['layer']==l for c in C)) for l in (1,2,3)})
    print('   missing: seen in <2 own solutions',sum(c['seen']<2 for c in C),'| seen >=2 and the rule rejects (dJ>=0)',sum(c['seen']>=2 and c['dJ']>=0 for c in C),'| seen >=2 and the rule would want it (dJ<0)',sum(c['seen']>=2 and c['dJ']<0 for c in C))
    print('   missing concepts already short in the learned language (1 operation):',sum(c['ops in learned language']<=1 for c in C),' 2:',sum(c['ops in learned language']==2 for c in C),' same as base:',sum(c['ops in learned language']==c['ops'] for c in C))
    for name,f in (('<2 seen',lambda c:c['seen']<2),('rejected',lambda c:c['seen']>=2 and c['dJ']>=0),('wanted',lambda c:c['seen']>=2 and c['dJ']<0)):
        g=[c['gain'] for c in C if f(c)]
        if g: print(f'   future value when added alone, {name}: n {len(g)} mean gain {sum(g)/len(g):+.1f} of 120, positive {sum(x>0 for x in g)}, negative {sum(x<0 for x in g)}',sorted(g))
    for l in (1,2,3): 
        g=[c for c in C if c['layer']==l]; 
        if g: print('   layer',l,'missing',len(g),'seen<2',sum(c['seen']<2 for c in g),'mean gain',round(sum(c['gain'] for c in g)/len(g),1),'dJ',sorted(c['dJ'] for c in g))
