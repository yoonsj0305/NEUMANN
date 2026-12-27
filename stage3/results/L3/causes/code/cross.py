"""Problem by problem: this analysis (witness formula, 16x budget) against the independent one of results/L3/extfail (true law by recurrence type)."""
import json,collections as C
X=json.load(open('/tmp/laws.json')); Y=json.load(open('/tmp/wit.json')); W={r['id']:r for r in json.load(open('out/ext_witness.json'))}; B={r['id']:r for r in json.load(open('out/bE.json'))}
D='/home/claude/d3/stage3/results/L3/abs/'; T=json.load(open(D+'truth.json')); v={}
for g in ('E1','E2','E3','E4','E5'):
    for e in json.load(open(f'/home/claude/abs2/runs/runs/eval_{g}.json')):
        if e['arm']=='RESET':
            for r in e['rows']: v[r['id']]='U' if r['p'][0] is None else 'V' if r['p'][0]==T[g]['problems'][r['id']]['judged'] else 'W'
def cls(a):
    if X[a]['cfin']:
        b=Y[a]['best']; n=None
        if Y[a]['laws']: 
            n=b[0] if isinstance(b,(list,tuple)) and b and isinstance(b[0],int) else b.get('size') if isinstance(b,dict) else b if isinstance(b,int) else None
            return 'linear, 3 past values suffice'
        return 'linear, 4 or more past values'
    return 'polynomial coefficients' if X[a]['prec'] else 'neither'
t=C.Counter()
for a in v: t[cls(a),v[a]!='V',W[a]['witness'] is not None,B.get(a,{}).get('16')=='V']+=1
print('evaluation problems by their class:',C.Counter(cls(a) for a in v))
for c in ('linear, 3 past values suffice','linear, 4 or more past values','polynomial coefficients','neither'):
    f=[a for a in v if cls(a)==c and v[a]!='V']; print(f'{c:34s} failures {len(f):4d} | our witness formula {sum(W[a]["witness"] is not None for a in f):3d} sizes {sorted(W[a]["witness"]["ops"] for a in f if W[a]["witness"])} | solved with 16x {sum(B[a]["16"]=="V" for a in f)}')
bad=[a for a in v if cls(a) in('linear, 4 or more past values','polynomial coefficients','neither') and v[a]!='V' and (W[a]['witness'] or B[a]['16']=='V')]
print('counted there as not in the language, but written or solved here:',len(bad),bad[:40]); print('  of these the formula uses products with x:',sum(bool(W[a]['witness']) and W[a]['witness']['kind']!='linear' for a in bad))
json.dump({'not in language there, expressible here':bad},open('out/cross.json','w'))
