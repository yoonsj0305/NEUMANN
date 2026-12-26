import sys,json,random
G,OUT=sys.argv[1:3]; sys.argv=['x']
exec(open('/home/claude/abs2/more320.py').read().split('def main(')[0])
H,P,V,T=layered(f'ABSVAL-DEV|H{G}','H',80,120); lv=[1,1,1,2,2,2,3,3]; key=lambda b:L.PROBE.raw(b)
sn,row=stream(P,L.form,(10,20,40,80)); lang=sn[80]['lang']; base=[{'arity':c['arity'],'body':c['body']} for c in lang.c]; known={key(c['body']) for c in base}
def solve(o,lg):
    E.MEMO.clear(); r,_=E.attempt(o,lg,1.0); return None if r['p'] is None else r['p']==T[o['id']]['judged']
U=[o for o in P if solve(o,lang) is None]; out=[]
S=[sol for sol in sn[80]['sols']]
for i,h in enumerate(H):
    if key(h['body']) in known: continue
    for kind,cs in (('hidden',[h]),('random',[L.shadow(L.Lang([h]),f'sig|{G}|{i}|{j}').c[0] for j in range(3)])):
        for c in cs:
            r=[solve(o,L.Lang(base+[{'arity':c['arity'],'body':c['body']}])) for o in U]
            out.append({'concept':i,'layer':lv[i],'kind':kind,'fits':sum(x is not None for x in r),'right':sum(x is True for x in r),'seen in own solutions':sum(bool(s.edges(c)) for s in S)})
json.dump({'group':G,'unsolved':len(U),'rows':out},open(OUT,'w')); print(G,len(U),[(q['kind'][0],q['fits'],q['right']) for q in out],flush=True)
