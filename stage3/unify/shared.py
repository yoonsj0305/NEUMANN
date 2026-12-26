"""Do the two domains share column laws, and do the answer rules agree? Recorded laws only. python3 shared.py > shared.txt"""
import json,glob,collections,ast,sys,math,tarfile,gzip,re; sys.path[:0]=['../recount','../results/L3/nf1']; import laws as RL
SYM={'add','mul','max','min'}
LOOSE=False
def norm(e):
    """a law written with its own previous value 'u', the row number or element 'x', constants open"""
    if isinstance(e,str): return 'k' if LOOSE and e!='u' else e
    a=[norm(z) for z in e[1:]]; a=sorted(a) if e[0] in SYM else a; return f"{e[0]}({','.join(a)})"
n=lambda s:s.count('(')
def fromlist(e):
    k=e[0]
    if k=='c': return '#'
    if k in 'xu': return k
    if k=='o': return (e[1],)+tuple(fromlist(z) for z in e[2:4] if z)
    if k=='s': return 'pos' if RL.skel(e)=='s[inc(u)]' else 'col'
    return 'end'
def listcols():
    out=[]
    for f in glob.glob('../mid1/run1/X.*.jsonl'):
        for l in open(f):
            r=json.loads(l)
            if r['arm']!='X' or r['v']!=1: continue
            s=set()
            for e in RL.parts(RL.P(r['law']).frame()):
                s.add(norm(fromlist(e)))
                for q in RL.subs(e):
                    if q[0]=='s': s.add(norm(fromlist(q[2])))
            out.append((r['id'],s))
    return out
def seqcols():
    tf=tarfile.open('../results/L3/abs/runs.tar.gz'); T=json.load(gzip.open('../results/L3/abs/truth.json.gz')); out=[]
    m={'x':'pos','r1':'u','r2':'u2','r3':'u3'}
    def tr(t): return m[t] if isinstance(t,str) else (t[0],)+tuple(tr(z) for z in t[1:])
    for w in('E1','E2','E3','E4','E5'):
        for r in json.load(tf.extractfile(f'runs/eval_{w}.json'))[0]['rows']:
            if not r['s'] or r['p'][3]!=T[w]['problems'][r['id']]['judged']: continue
            s=r['s']; c=set()
            if s[0]=='R': c.add('add(col,u)')
            c.add(norm(tr(ast.literal_eval(re.search(r'T\[(.*?)\]+$',s).group(1))))); out.append((r['id'],c))
    return out
A,B=listcols(),seqcols(); a=collections.Counter(z for _,s in A for z in s if n(z)); b=collections.Counter(z for _,s in B for z in s if n(z)); both=set(a)&set(b)
print('right answers: lists',len(A),'external sequences',len(B),'| different column laws',len(a),len(b),'| in both',len(both),sorted(((n(z),z,a[z],b[z]) for z in both)))
for k in(1,2,3): print('  laws with',k,'or more operations in both domains:',len([z for z in both if n(z)>=k]),'| list answers touching one',sum(any(z in both and n(z)>=k for z in s) for _,s in A),'sequence answers',sum(any(z in both and n(z)>=k for z in s) for _,s in B))
# ---- one answer rule for both? the sequence engine's rule (nf1/verdict.py, frozen) put on what the table program answered on sequences
import importlib.util; src=open('../results/L3/nf1/verdict.py').read(); g={'math':math}; exec('def code'+src.split('def code',1)[1].split('def rule',1)[0],g); evidence=g['evidence']
D={}; it=iter(open('../mid1/seq.txt').read().split('\n'))
for l in it:
    if l: i=l.split()[0]; D[i]=[list(map(int,next(it).split())) for _ in range(2)]
E=json.load(open('../mid1/seq_engine.json')); c=collections.Counter()
for f in glob.glob('../mid1/run1/seqG.*.txt'):
    for l in open(f):
        r=json.loads(l)
        if r['v'] not in(0,1): continue
        z=D[r['id']][0]; y=z[2+z[0]:]; P=RL.parts(RL.P(r['law']).frame()); o=sum(RL.ops(e)+sum(q[0]=='s' for q in RL.subs(e)) for e in P); lf=sum(sum(q[0] in 'xuc' for q in RL.subs(e)) for e in P)
        c['right' if r['v'] else 'wrong','kept' if evidence(y)-o*3.585-lf*2>=-10 else 'silenced']+=1
print('table program on used sequences, under the sequence engine\'s own answer rule:',dict(c))
u=collections.Counter()
for f in glob.glob('../mid1/run1/seqG.*.txt'):
    for l in open(f): r=json.loads(l); u[('engine right' if E[r['id']]['right'] else 'engine not', {1:'table right',0:'table wrong'}.get(r['v'],'table silent'))]+=1
print(dict(u))
# ---- the same count with every column except the law's own previous value written alike (a position, an element, another column are all 'a column')
LOOSE=True; A,B=listcols(),seqcols(); a=collections.Counter(z for _,s in A for z in s if n(z)); b=collections.Counter(z for _,s in B for z in s if n(z)); both=set(a)&set(b)
print('written loosely: in both',len(both),'| with 2 or more operations',sorted((n(z),z,a[z],b[z]) for z in both if n(z)>1),'| with 1',sorted(((z,a[z],b[z]) for z in both if n(z)==1),key=lambda q:-q[1]*q[2]))
