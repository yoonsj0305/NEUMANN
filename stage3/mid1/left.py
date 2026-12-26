"""What the unsolved ones of the 81 would need, read from the evaluator's tables (defs.py) against what the contract let the mechanism read. python3 left.py <arm file prefix>"""
import sys,json,glob,ast; sys.path.insert(0,'../results/L3/midq'); import os
def load(a):
    d={}
    for f in glob.glob(f'run1/{a}.*.jsonl'):
        for l in open(f):
            r=json.loads(l)
            if r['arm']!='X-': d[r['id']]=r
    return d
cwd=os.getcwd(); import defs
def lacks(i):
    p=defs.ALL[i]; t=' '.join(ast.unparse(e) for e in [e for _,e in p.cols]+[z for w,rp,k,v in p.pieces for z in(k,v)]); o=[]
    if 'at(' in t: o.append('address')
    if 'T(' in t: o.append('whole table for each row')
    if i in('c176','c204'): o.append('another column one row away')
    if sum(w=='r' for w,*_ in p.pieces)>1: o.append('two passes over the rows')
    if any(w=='s' for w,*_ in p.pieces): o.append('reorder by a column')
    return o
S81=[i for i in defs.ALL if i not in('c028','c228','c250')]
if __name__=='__main__':
    ds=[load(a) for a in sys.argv[1:]]; no=[i for i in S81 if all(d[i]['v']!=1 for d in ds)]; print('unsolved by all of',sys.argv[1:],len(no)); c={}
    for i in no: c.setdefault(' + '.join(lacks(i)) or 'nothing: within reach, the laws are only long',[]).append(i)
    for k,v in sorted(c.items(),key=lambda z:-len(z[1])): print(len(v),k,' '.join(v))
