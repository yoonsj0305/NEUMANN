"""The 84 list functions written as tables: one row per element, columns made only with the substrate's existing number operations
(+ * // % min max, - that stops at 0), reading the first or last element, the previous row (u: this column one row up), sort/rev/dedup of the input.
Written by hand from the published definitions; this is the evaluator's key, never given to an engine. python3 defs.py checks all 32 examples.
In c024 and c113 the published wording is the reverse of the published examples; the examples were followed.
Line:  id | source of rows | columns | pieces.  A piece is where:count:value; where = r (every row) or z (once, after the rows' columns are known).
x_F x_L x_D  first, last, next-row value of a column; at(p) the element at place p; T(e) sum of e over all rows j with y = that element; t = 0..count-1; name ending in 1 starts from 1."""
import ast,json,sys
D='''
c005|xs|i=u+1|r:eq(i,x_F+1):x
c010|xs|i=u+1|r:min(i-1,(x_F+2)-i):x
c015|xs|i=u+1;d=x_D|r:min(i-(x_F+1),(d_F+3)-i):x
c024|xs|i=u+1|r:1+eq(i,1):no(t)*x+t*(8-3*min(1,x_F-4))
c027|xs|i=u+1;d=x_D|r:no(eq(i,3-eq(x_F,d_F))):x
c028|xs|i=u+1;d=x_D|r:no(eq(i,3-min(1,x_F-d_F))):x
c031|xs|i=u+1;d=x_D;e=eq(x_F,d_F)|r:e*(i-2)+no(e)*((i_L-1)-i):x
c032|xs|i=u+1;e=min(1,x_F-x_L)|r:e*(i-2)+no(e)*((i_L-1)-i):x
c035|xs|i=u+1;s=eq(at(2),at(3));p=(i+eq(i,2-s)*(1+2*s))-eq(i,3+s)*(1+2*s)|r:1:at(p)
c036|xs|i=u+1;s=no(at(2)-at(3));p=(i+eq(i,2-s)*(1+2*s))-eq(i,3+s)*(1+2*s)|r:1:at(p)
c039|xs|i=u+1|r:1:x/z:eq(i_L,3)+eq(i_L,9):i_L
c040|xs|a=u+eq(x,3);b=u+eq(x,9)|r:1:x/z:min(1,a_L+b_L):9-6*min(1,a_L)
c063|xs|i=u+1|r:i-(x_F+1):x
c073|xs|i=u+1|r:1:x+i
c074|xs||r:x-7:x
c085|xs|i=u+1|r:eq(i,x_F+1):x
c088|xs|i=u+1;s=eq(at(2),at(3));p=(i+eq(i,2-s)*(1+2*s))-eq(i,3+s)*(1+2*s)|r:1:at(p)
c089|xs|i=u+1;s=no(at(2)-at(3));p=(i+eq(i,2-s)*(1+2*s))-eq(i,3+s)*(1+2*s)|r:1:at(p)
c099|xs||r:x-49:x
c111|sort||z:=x_F:x_L
c113|xs||r:x_F-x%10:x
c118|xs|i=u+1|r:1:at(((i+x_L)-1)%i_L+1)
c119|xs||z:no(eq(x_F,8)):8/r:1:x/z:no(eq(x_L,8)):8
c123|xs|i=u+1|r:eq(i,x_L):x
c124|xs||z:1:at(at(x_F))
c125|xs||r:eq(x//10,x_F//10):x
c129|xs|i=u+1;d=x_D|r:min(i-(x_F+1),(d_F+3)-i):x
c130|xs|i=u+1|r:min(i-1,(x_F+2)-i):x
c131|xs||r:no((x//10)%2):x
c134|xs|i=u+1;d=x_D|r:no(min((i+1)-x_F,(d_F+1)-i)):x
c139|xs||r:no(eq(x,lo)+eq(x,hi)):x
c141|xs|i=u+1;d=x_D;e=eq(i,x_F+2)|r:i-2:no(e)*x+e*d_F
c143|xs|e=eq(x,hi)|r:1:no(e)*x+e*lo
c147|xs|i=u+1|r:2:no(t)*x+t*i
c149|xs|i=u+1|r:i-1:x*x_F
c150|xs||r:=1+(x-x_F):min(x,x_F+t)
c154|xs||r:1:x+2*x*no(x%2)
c155|xs|i=u+1|r:1:x*i
c158|xs|i=u+1|r:1:eq(x,i)
c159|xs||z:=hi:T(eq(y,t+1))
c161|xs|i=u+1|r:1:(x+i_L)-i
c167|xs||r:no(x%3):x
c168|xs|i=u+1|z:=10-min(1,11-i_L):t+1+min(1,(t+2)-i_L)
c171|xs|s=u+x|r:1:s
c172|xs|s1=u*x|r:1:s1
c174|xs|i=u+1|r:(nu+1)-i:x
c175|xs|i=u+1;m=max(u,x);b=m-x;w=eq(x,m)*(m-m_U)+no(i-1)|r:w:x
c176|xs|i=u+1|r:i_L-i:x+x_D
c182|xs|i=u+1|r:no(i%3):x
c183|xs|i=u+1|r:eq(x,x_F)*(i-1):i-1
c184|xs|i=u+1|r:(x%2)*no(i%2):x
c185|xs|s=u+x|z:1:x_F/z:1:(s_L-x_F)-x_L/z:1:x_L
c186|xs||r:x-x_F:x
c190|xs||z:=((x_L+2)-x_F)//2:x_F+2*t
c194|rev|i=u+1|z:1:i_L/r:1:x/z:1:i_L
c197|xs||r:1:T(eq(y,x))
c199|sort|i=u+1|r:2:no(t)*i+t*x
c201|xs||r:x-x_F:x/r:x_F-x:x
c202|xs|i=u+1|r:no(x%2):i
c203|xs|i=u+1|r:1:i*lo
c204|xs|i=u+1|r:eq(x_D,0)*(i_L-i):x
c205|xs|e=no(x%4);p1=u*(e*x+no(e))|z:1:p1_L
c206|xs|d=x_D|r:min(x-min(x_F,d_F),max(x_F,d_F)-x):x
c207|xs|i=u+1|r:1:x+at((i_L+1)-i)
c208|xs|i=u+1|r:(i+x_L)-i_L:x
c214|xs|i=u+1|r:(i-1)*no(eq(i,x_F+1)):x
c215|xs|i=u+1;e=eq(i,x_F+1)|r:i-1:no(e)*x+e*i_L
c218|xs|i=u+1|r:eq(x,x_F)*(i-1):x
c220|xs|i=u+1|r:1:x*(2+i_L%2)
c221|xs|s=u+x*no(x%2)|z:1:s_L
c222|xs|i=u+1|r:1:i_L
c228|xs|i=u+1|r:1:T(eq(y,x)*min(1,(i+1)-j))
c229|rev|i=u+1|r:(x_L+1)-i:x
c230|xs||z:=(hi-lo)//2+1:lo+2*t
c232|xs|i=u+1;s=u+x|z:1:s_L//i_L
c233|dedup||r:1:T(eq(y,x))
c236|xs||r:no(x%2):x//2
c237|dedup|s=u+x|r:1:s
c238|xs||r:no(T(eq(y,x))-1):x
c240|xs|i=u+1;c=u+eq(x,i_L)|z:1:c_L
c241|xs|c=u+no(x%2)|z:1:c_L
c245|xs|c=u+eq(x,x_F)|z:1:c_L-1
c247|xs|z=u+eq(x,0)|r:no(z):x
c250|xs|i=u+1;z=u+eq(x,0);k=(100*z+99)-i|s:min(1,x):x
'''
class N(int):
    def __sub__(a,b): return N(max(0,int(a)-int(b)))
    def __rsub__(a,b): return N(max(0,int(b)-int(a)))
    def __add__(a,b): return N(int(a)+int(b))
    __radd__=__add__
    def __mul__(a,b): return N(int(a)*int(b))
    __rmul__=__mul__
    def __floordiv__(a,b): return N(int(a)//int(b))
    def __mod__(a,b): return N(int(a)%int(b))
    def __rfloordiv__(a,b): return N(int(b)//int(a))
    def __rmod__(a,b): return N(int(b)%int(a))
eq=lambda a,b:N(int(a)==int(b)); no=lambda a:N(1)-a; SRC=dict(xs=lambda x:x,rev=lambda x:x[::-1],sort=lambda x:tuple(sorted(x)),dedup=lambda x:tuple(dict.fromkeys(x)))
mn=lambda *a:N(min(map(int,a))); mx=lambda *a:N(max(map(int,a)))
class Lz(ast.NodeTransformer):
    def visit_Constant(s,n): return ast.Call(ast.Name('N',ast.Load()),[n],[])
    def visit_Call(s,n):
        s.generic_visit(n)
        if getattr(n.func,'id','')=='T': n.args=[ast.Lambda(ast.arguments([],[ast.arg('y'),ast.arg('j')],None,[],[],None,[]),n.args[0])]
        return n
def comp(tree): return compile(ast.fix_missing_locations(ast.Expression(Lz().visit(tree))),'d','eval')
class Prog:
    """src, cols [(name, ast)], pieces [(where, repeat, count ast, value ast)]"""
    def __init__(s,src,cols,pieces): s.src,s.cols,s.pieces=src,cols,pieces; s.c=None
    @staticmethod
    def parse(l):
        i,src,c,p=l.split('|'); P=lambda e:ast.parse(e,mode='eval').body; ps=[]
        for q in p.split('/z:') if False else __import__('re').split(r'/(?=[rzs]:)',p):
            w,k,v=q.split(':'); ps.append((w,k[0]=='=',P(k.lstrip('=')if k[0]!='=' else k[1:]),P(v)))
        # a count given with '=' repeats; otherwise any nonzero count keeps one, except constants and 1+...
        return i,Prog(src,[(a.split('=',1)[0],P(a.split('=',1)[1])) for a in c.split(';') if a],ps)
    def run(s,x0):
        import copy
        if s.c is None: s.c=([(n,comp(copy.deepcopy(e))) for n,e in s.cols],[(w,rp,comp(copy.deepcopy(k)),comp(copy.deepcopy(v)),ast.unparse(k)) for w,rp,k,v in s.pieces])
        x0=tuple(map(N,x0)); xs=SRC[s.src](x0); n=len(xs); C={'x':list(xs)}; z=N(0)
        B=dict(N=N,eq=eq,no=no,min=mn,max=mx,lo=min(x0,default=z),hi=max(x0,default=z),nu=N(len(set(x0))),at=lambda p:xs[int(p)-1] if 1<=int(p)<=n else z,T=lambda f:N(sum(int(f(y,N(j+1))) for j,y in enumerate(x0))))
        def br(e):
            for c,v in C.items(): e[c+'_F']=v[0] if v else z; e[c+'_L']=v[-1] if v else z
        def rowenv(r):
            e=dict(B); br(e)
            for c,v in C.items(): e[c]=v[r]; e[c+'_D']=v[r+1] if r+1<n else z; e[c+'_U']=v[r-1] if r else z
            return e
        for name,code in s.c[0]:
            v=[]; u=N(1) if name[-1]=='1' else z
            for r in range(n):
                e=rowenv(r); e['u']=u; u=eval(code,e); v.append(u)
            C[name]=v
        out=[]
        for w,rp,k,v,txt in s.c[1]:
            rows=range(n) if w!='z' else [None]
            if w=='s': rows=sorted(rows,key=lambda r:int(C['k'][r]))
            for r in rows:
                if r is None: e=dict(B); br(e)
                else: e=rowenv(r)
                c=int(eval(k,e))
                if not rp and not txt.isdigit() and not txt.startswith('1 +'): c=min(1,c)
                if c>200: raise ValueError
                for t in range(c): e['t']=N(t); out.append(int(eval(v,e)))
        return tuple(out)
def ops(e):
    n=0
    for a in ast.walk(e):
        if isinstance(a,ast.BinOp): n+=1
        elif isinstance(a,ast.Call): n+={'eq':4,'no':1,'min':1,'max':1,'at':1,'T':1}[a.func.id]
        elif isinstance(a,ast.Name) and a.id not in('x','u','t','y','j','eq','no','min','max','at','T'): n+= {'lo':2,'hi':3,'nu':2}.get(a.id, 1 if a.id[-2:] in('_F','_L','_D','_U') else 0)
    return n
ALL=dict(Prog.parse(l) for l in D.strip().split('\n'))
def ex(i):
    d=json.load(open(f'../ar59/listfn/{i}.json'))['examples'][:32]; p=lambda s:(lambda v:tuple(v) if isinstance(v,list) else (v,))(json.loads(s)); return [(p(e['input']),p(e['target'])) for e in d]
if __name__=='__main__':
    bad=0
    for i,p in ALL.items():
        E=ex(i); w=[]
        for k,(x,y) in enumerate(E):
            try: o=p.run(x)
            except Exception as g: o=repr(g)
            if o!=y: w.append((k,x,y,o))
        if w: bad+=1; print(i,len(w),w[:2])
    print('tables',len(ALL),'wrong on some example',bad)
