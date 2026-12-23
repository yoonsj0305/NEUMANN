"""Evaluator for finite systems of self-referential columns, used only to CHECK definitions written by hand (nothing is searched, no engine is touched).
A definition may use the twelve operations of nsub.sem and one kind of read, c[address], where the address is itself such a term:
  composition      terms over the twelve operations
  reference        a read of an earlier column at a computed address
  self-reference   a read of the column itself at a strictly smaller address (checked at run time); an empty cell reads 0
Every operation result must satisfy the engine's bound (<= 10**15), division by 0 is an error; both abort. Constants are abbreviations for inc/dbl
chains over sub(t,t) and are counted that way. Definitions are translated to C only for speed."""
import subprocess,tempfile,os,ctypes
BOUND=10**15
class T:
    def __init__(s,op,*a): s.op=op; s.a=a
    def __add__(s,o): return T('add',s,w(o))
    def __radd__(s,o): return w(o)+s
    def __sub__(s,o): return T('sub',s,w(o))               # truncated, as in the engine
    def __rsub__(s,o): return w(o)-s
    def __mul__(s,o): return T('mul',s,w(o))
    __rmul__=__mul__
    def __floordiv__(s,o): return T('div',s,w(o))
    def __mod__(s,o): return T('mod',s,w(o))
def w(x): return x if isinstance(x,T) else T('const',x)
t=T('t')
def rd(c,a): return T('read',c,w(a))
def mx(a,b): return T('max',w(a),w(b))
def mn(a,b): return T('min',w(a),w(b))
def sq(a): return T('sq',w(a))
def lt(a,b): return mn(1,w(b)-a)                          # [a<b]
def le(a,b): return 1-(w(a)-b)
def ne(a,b): return mn(1,(w(a)-b)+(w(b)-a))
def eq(a,b): return 1-((w(a)-b)+(w(b)-a))
def csize(n):                                             # operations that build n from sub(t,t) with inc and dbl
    return 1+(0 if n==0 else bin(n).count('1')+n.bit_length()-1)
def size(e): return csize(e.a[0]) if e.op=='const' else 0 if e.op=='t' else (1+size(e.a[1])) if e.op=='read' else 1+sum(size(x) for x in e.a)
PRE="""#include <stdio.h>
#include <stdlib.h>
typedef unsigned long long u; static const char*W="";
static inline u B(unsigned __int128 v){ if(v>1000000000000000ULL){printf("bound %s\\n",W);exit(3);} return (u)v; }
static inline u add(u a,u b){return B((unsigned __int128)a+b);} static inline u mul(u a,u b){return B((unsigned __int128)a*b);}
static inline u sub(u a,u b){return a>b?a-b:0;} static inline u dv(u a,u b){if(!b){printf("div0 %s\\n",W);exit(3);}return a/b;}
static inline u md(u a,u b){if(!b){printf("mod0 %s\\n",W);exit(3);}return a%b;} static inline u mx(u a,u b){return a>b?a:b;} static inline u mn(u a,u b){return a<b?a:b;}
"""
def c(e,me):
    o=e.op
    if o=='const': return f'{e.a[0]}ULL'
    if o=='t': return 't'
    if o=='sq': x=c(e.a[0],me); return f'({{u q_={x}; mul(q_,q_);}})'
    if o=='read':
        n,a=e.a; return f'({{u q_={c(a,me)}; '+(f'if(q_>=t&&t){{printf("self-read not earlier: {n} %llu\\n",t);exit(3);}} t?C_{n}[q_]:0;' if n==me else f'if(q_>=N_{n}){{printf("read outside {n} %llu\\n",q_);exit(3);}} C_{n}[q_];')+'})'
    return f"{dict(div='dv',mod='md',max='mx',min='mn').get(o,o)}({c(e.a[0],me)},{c(e.a[1],me)})"
def run(cols,out,shown):
    """cols: list of (name, term, number of cells), each reading only itself or earlier columns; out: term in t for the answer; returns its first values"""
    names=[]; s=PRE
    def check(e,me):
        if e.op=='read':
            assert e.a[0] in names or e.a[0]==me,e.a[0]; check(e.a[1],me)
        else:
            for x in e.a:
                if isinstance(x,T): check(x,me)
    for n,e,N in cols: check(e,n); names.append(n); s+=f'static u N_{n}={N}ULL; static u*C_{n};\n'
    check(out,None); s+='int main(){u t;\n'
    for n,e,N in cols: s+=f'C_{n}=malloc(8*N_{n}); W="{n}"; for(t=0;t<N_{n};t++) C_{n}[t]={c(e,n)};\n'
    s+=f'W="out"; for(t={shown[0]};t<{shown[1]};t++) printf("%llu\\n",(u)({c(out,None)})); return 0;}}\n'
    d=tempfile.mkdtemp(); open(d+'/a.c','w').write(s); subprocess.run(['gcc','-O2','-w','-o',d+'/a',d+'/a.c'],check=True)
    r=subprocess.run([d+'/a'],capture_output=True,text=True)
    if r.returncode: raise RuntimeError(r.stdout[-200:])
    return [int(x) for x in r.stdout.split()]
def cost(cols,out): return dict(columns=len(cols),operations=sum(size(e) for _,e,_ in cols)+size(out),cells=sum(N for *_,N in cols))
# --- the walk: a loop nest becomes one column. L(n) inner steps for each n; cell t belongs to n=row(t), step j=t-off(n)
def walk(p,L,h,nmax,cells):
    """columns p_off, p_row, p_sum for sum_{j<L(n)} h(n,j); an empty loop still takes one cell. Returns (cols, answer as a function of n)"""
    off=(p+'off', rd(p+'off',t-1)+T('mul',mn(1,t),mx(1,L(t-1))), nmax+2)
    row=(p+'row', rd(p+'row',t-1)+mn(1,t)*le(rd(p+'off',rd(p+'row',t-1)+1),t), cells)
    n=rd(p+'row',t); j=t-rd(p+'off',n)
    S=(p+'sum', rd(p+'sum',t-1)+lt(j,L(n))*h(n,j), cells)
    ans=lambda m: T('mul',lt(0,rd(p+'off',w(m)+1)),rd(p+'sum',rd(p+'off',w(m)+1)-1))-T('mul',lt(0,rd(p+'off',m)),rd(p+'sum',rd(p+'off',m)-1))
    return [off,row,S],ans
