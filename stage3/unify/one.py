"""One state for every recorded law, and one reader for that state. Nothing here solves anything: recorded laws are rewritten as columns of a table and run again.
state   tables: {name: rows}      rows = the values standing at each row (a list, or the row numbers of a sequence)
        columns: {(table, name): Column(start, law)}   start = values given by observation for the first rows; or ('v', k): above the first row stands k
law     ('x',) the row's own value | ('c',k) | ('v',col,up) a column 'up' rows above, itself included | ('F',table,col) ('L',table,col) its first or last row
        ('o',op,a,b) the substrate's 12 number operations | ('t',grid,a,b) a finite table grid[a][b] (a law with no formula)"""
import sys; sys.setrecursionlimit(200000)
BOUND=10**15
OP=dict(inc=lambda a,b:a+1,dec=lambda a,b:max(a-1,0),dbl=lambda a,b:2*a,half=lambda a,b:a//2,sq=lambda a,b:a*a,add=lambda a,b:a+b,sub=lambda a,b:max(a-b,0),mul=lambda a,b:a*b,div=lambda a,b:a//b if b else None,mod=lambda a,b:a%b if b else None,max=lambda a,b:max(a,b),min=lambda a,b:min(a,b))
class State:
    def __init__(s): s.rows={}; s.col={}; s.m={}
    def cell(s,t,c,r):
        k=(t,c,r)
        if k in s.m: return s.m[k]
        start,law=s.col[t,c]
        if start and start[0]=='v': v=start[1] if r<0 else s.ev(law,t,r)
        else: v=None if r<0 else start[r] if r<len(start) else s.ev(law,t,r)
        s.m[k]=v; return v
    def ev(s,e,t,r):
        k=e[0]
        if k=='x': return s.rows[t][r]
        if k=='c': return e[1]
        if k=='v': return s.cell(t,e[1],r-e[2])
        if k in 'FL':
            n=len(s.rows[e[1]])
            if not n: st=s.col[e[1],e[2]][0]; return st[1] if k=='L' and st and st[0]=='v' else 0
            return s.cell(e[1],e[2],0 if k=='F' else n-1)
        a=s.ev(e[2],t,r)
        if a is None: return None
        b=s.ev(e[3],t,r) if e[3] is not None else 0
        if b is None: return None
        v=e[1][a][b] if k=='t' else OP[e[1]](a,b)
        return None if v is None or v>BOUND else v
    def column(s,t,c): return [s.cell(t,c,r) for r in range(len(s.rows[t]))]
def term(t,env):
    """a sequence engine's term -> law; env maps its leaves"""
    if isinstance(t,int): return ('c',t)
    if isinstance(t,str): return env[t]
    return ('o',t[0],term(t[1],env),term(t[2],env) if len(t)>2 else None)
def feats(st):
    """what the state had to offer for these columns"""
    f=set()
    def go(e,c):
        k=e[0]
        if k=='v' and e[2]>0: f.add('own value 1 row up' if e[1]==c and e[2]==1 else 'own value 2-3 rows up' if e[1]==c else 'another column, rows above')
        if k=='v' and e[2]==0: f.add('another column, same row')
        if k in 'FL': f.add('first or last row')
        if k=='t': f.add('law without a formula (finite table)')
        for a in e[1:]:
            if isinstance(a,tuple) and a and a[0] in('x','c','v','F','L','o','t'): go(a,c)
    for (t,c),(start,law) in st.col.items():
        if law: go(law,c)
        if start and start[0]!='v': f.add('first rows given by observation')
    return f
