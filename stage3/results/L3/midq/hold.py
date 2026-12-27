"""Can the PRESENT list language hold them?  Builds, by a fixed translation, a structure C[q -> F[R]] of the frozen engine (l3lst.py) from each table and runs it
with the engine's own evaluator on all 32 examples. No operation is added. The recursion's answer list carries the columns in its first places and a last marker drops them.
python3 hold.py > hold.txt.  An evaluator's construction, not a discovery; lengths are upper bounds. Not translated: a sum over all rows for each row, a reversal inside groups (undecided here), and a repeat whose
length is a value. The last cannot be held: every operation at most doubles a list and the fold takes one step per element, so for inputs of one length the length of the
answer is bounded by a constant, while 'repeat N times' is not. (Unrolling up to a largest value would fit the examples only.)"""
import sys,ast,json; sys.path.insert(0,'../../..'); import l3lst as L; from defs import *
sys.setrecursionlimit(100000)
b=lambda o,x,y:(o,x,y); add=lambda x,y:y if x=='0' else x if y=='0' else b('add',x,y); sub=lambda x,y:b('sub',x,y); mul=lambda x,y:y if x=='1' else x if y=='1' else b('mul',x,y)
no_=lambda a:sub('1',a); eq_=lambda x,y:no_(add(sub(x,y),sub(y,x))); sel=lambda c,x,y:add(mul(c,x),mul(no_(c),y)); one=lambda a:b('min','1',a)
def lit(n):
    if n<10: return str(n)
    return {10:('inc','9'),11:('inc',('inc','9')),12:('add','9','3'),49:('sq','7'),200:('dbl',('sq',('inc','9'))),256:('sq',('sq','4')),300:('mul','3',('sq',('inc','9'))),625:('sq',('sq','5'))}[n]
two=lambda d:('dedup',('cons',d,('cons','1','nil')))
front=lambda c,v,l:('tail',('tail',('cat',two(no_(c)),('cons',v,l)))); back=lambda c,v,l:('init',('init',('cat',('cat',l,('cons',v,'nil')),two(no_(c)))))
def times(f,n,x):
    for _ in range(n): x=(f,x)
    return x
S=dict(xs='xs',rev=('rev','xs'),sort=('sort','xs'),dedup=('dedup','xs'),xx=('cat','xs','xs'),zz=('il','xs',('rev','xs'))); safe=lambda t:('hd',('cat',t,('cons','0','nil')))
def feeds(src): s=S[src]; return dict(x_F=safe(s),x_L=safe(('rev',s)),d_F=safe(('tail',s)),lo=safe(('sort','xs')),hi=safe(('rev',('sort','xs'))),**{f'a{k}':safe(times('tail',k-1,s)) for k in(1,2,3,4)})
sw='eq(p,1)*a1+eq(p,2)*a2+eq(p,3)*a3+eq(p,4)*a4+min(1,p-4)*x'
ALT=dict(c035='i=u+1;s=eq(a2,a3)',c036='i=u+1;s=no(a2-a3)',c088='i=u+1;s=eq(a2,a3)',c089='i=u+1;s=no(a2-a3)')
ALT={k:f'{k}|xs|{v};p=(i+eq(i,2-s)*(1+2*s))-eq(i,3+s)*(1+2*s)|r:1:{sw}' for k,v in ALT.items()}
ALT.update(c176='c176|xs|i=u+1;q=x|r:i-1:x+q_U',c204='c204|xs|i=u+1;q=x|r:eq(x,0)*(i-1):q_U',
  c118='c118|xx|i=u+1;n=i_L//2;w=x_L%max(1,n)|r:min(i-w,(n+w+1)-i):x',c124='c124|xx|i=u+1;m=u+eq(i,x_F)*x;v=u+min(1,i-i_L//2)*eq(i-i_L//2,m)*x|z:1:v_L',
  c201='c201|xx|i=u+1;w=min(1,i-i_L//2)|r:no(w)*(x-x_F)+w*(x_F-x):x',c207='c207|zz|i=u+1;q=x|r:no(i%2):x+q_U')
def build(i):
    p=Prog.parse(ALT[i])[1] if i in ALT else ALL[i]; txt=' '.join(ast.unparse(e) for e in [e for _,e in p.cols]+[z for w,rp,k,v in p.pieces for z in(k,v)])
    if 'T(' in txt or 'at(' in txt or any(w=='s' for w,*_ in p.pieces) or (any(rp for _,rp,_,_ in p.pieces) and i!='c168'): return None
    names=[c for c,_ in p.cols if not(c=='d')]; cols=[(c,e) for c,e in p.cols if c!='d']; FD=feeds(p.src); used=[f for f in FD if __import__('re').search(r'\b'+f+r'\b',txt)]
    Ls=[c for c in names if c+'_L' in txt]; firstz=[z for z in p.pieces if z[0]=='z']; pre=[]; ps=list(p.pieces)
    while len(ps)>1 and ps[0][0]=='z' and any(z[0]=='r' for z in ps): pre.append(ps.pop(0))
    rows=[z for z in ps if z[0]=='r']; post=[z for z in ps if z[0]=='z']
    if ps!=rows+post or len(rows)>1: return None
    nu='nu' in txt; twop=bool(nu or pre or (Ls and any(c+'_L' in ' '.join(ast.unparse(e) for e in [e for _,e in cols]+[z for _,_,k,v in rows for z in(k,v)]) for c in Ls)))
    # state: k (steps), g (second pass), feeds, columns, stored last values
    st=['k']+(['g'] if twop else [])+used+names+([c+'_L' for c in Ls]+(['nu'] if nu else []) if twop else []); K=len(st); Z=times(None,0,'nil')
    for _ in range(K): Z=('cons','0',Z)
    old={s:('hd',times('tail',j,('cat','Y',Z))) for j,s in enumerate(st)}; nf=len(used)
    m2=one(sub('h',lit(300))); m1=mul(one(sub('h',lit(200))),no_(m2)); row=mul(one(sub(('inc',old['k']),lit(nf))),no_(one(sub('h',lit(200)))))
    new={'k':('inc',old['k'])}
    for j,f in enumerate(used): new[f]=sel(eq_(old['k'],lit(j)),'h',old[f])
    def tr(e,cur,env):
        if isinstance(e,ast.Constant): return lit(e.value)
        if isinstance(e,ast.Name):
            n=e.id
            if n=='x': return 'h'
            if n=='u': return old[cur]
            if n in env: return env[n]
            if n[-2:]=='_U': return old[n[:-2]]
            if n in used: return old[n]
            if n[-2:]=='_L' and n[:-2] in names: return old[n] if twop and not env.get('#end') else old[n[:-2]]
            if n=='nu': return old['nu']
            raise KeyError(n)
        if isinstance(e,ast.BinOp):
            o={ast.Add:'add',ast.Sub:'sub',ast.Mult:'mul',ast.FloorDiv:'div',ast.Mod:'mod'}[type(e.op)]; x,y=tr(e.left,cur,env),tr(e.right,cur,env)
            return (o,x,('max','1',y)) if o in('div','mod') and not isinstance(e.right,ast.Constant) else (o,x,y)
        f=e.func.id; a=[tr(z,cur,env) for z in e.args]
        return eq_(*a) if f=='eq' else no_(a[0]) if f=='no' else (f,a[0],a[1])
    env={}
    for c,e in cols:
        now=tr(e,c,env); env[c]=now; init='1' if c[-1]=='1' else '0'
        first=mul(eq_(old['k'],lit(nf)),row) if init=='1' and not twop else None
        o=sel(first,'1',old[c]) if first else old[c]
        if first: now=ast_sub(e,c,o,tr,env); env[c]=now
        new[c]=sel(m1,init,sel(row,now,old[c])) if twop else sel(row,now,old[c])
    if twop:
        new['g']=add(old['g'],m1)
        for c in Ls: new[c+'_L']=sel(m1,old[c],old[c+'_L'])
        if nu: new['nu']=sel(m1,old['i'],old['nu'])
    O=times('tail',K,'Y')
    def emit(O,when,z,env,ex_env):
        w,rp,k,v=z; s=ast.unparse(k); n=10 if rp else k.value if isinstance(k,ast.Constant) else 2 if s.startswith('1 +') else 1; kk=tr(k,None,ex_env)
        for t in range(n):
            c=one(sub(kk,lit(t))) if n>1 else one(kk); O=back(mul(when,c),tr(v,None,dict(ex_env,t=lit(t))),O)
        return O
    for z in pre: O=emit(O,m1,z,env,{'#end':1})
    for z in rows: O=emit(O,mul(row,old['g']) if twop else row,z,env,env)
    for z in post: O=emit(O,m2,z,env,{'#end':1})
    for s in reversed(st): O=front(no_(m2),new[s],O)
    q=S[p.src]; tail=('cat',q,('cons',lit(625),'nil')); tail=('cat',S['dedup'] if nu else q,('cons',lit(256),tail)) if twop else tail
    for f in reversed(used): tail=('cons',FD[f],tail)
    return ('C',('rev',tail),('F',(O,())))
def ast_sub(e,c,o,tr,env):
    class V(ast.NodeTransformer):
        def visit_Name(s,n): return ast.Name('#u',ast.Load()) if n.id=='u' else n
    import copy; return tr(V().visit(copy.deepcopy(e)),c,dict(env,**{'#u':o}))
def ev(t,env,memo):
    """the engine's apply(), with shared parts evaluated once"""
    if isinstance(t,str): return env[t] if t in env else L.LITS.get(t,() if t=='nil' else None)
    if id(t) in memo: return memo[id(t)]
    a=[ev(z,env,memo) for z in t[1:]]; r=None if any(z is None for z in a) else L.apply(t[0],*a); memo[id(t)]=r; return r
def run(s,x):
    q=ev(s[1],{'xs':x},{}); R,Y=s[2][1]
    for h in reversed(q):
        Y=ev(R,{'h':h,'Y':Y},{})
        if Y is None or len(Y)>L.BIGL: return None
    return Y
def dag(t,seen):
    if isinstance(t,str) or t in seen: return 0
    seen.add(t); return 1+sum(dag(z,seen) for z in t[1:])
if __name__=='__main__':
    J={}
    for i in ALL:
        try: s=build(i)
        except KeyError as g: print(i,'not built',repr(g)); J[i]=None; continue
        if s is None: print(i,'not built'); J[i]=None; continue
        ok=sum(run(s,x)==y for x,y in ex(i)); n=dag(s[1],set())+dag(s[2][1][0],set()); J[i]=dict(ok=ok,ops=n); print(i,'right',ok,'/ 32  distinct operations',n)
    json.dump(J,open('hold.json','w')); g=[v['ops'] for v in J.values() if v and v['ok']==32]; out=[i for i in ALL if any(rp for _,rp,_,_ in ALL[i].pieces) and i!='c168']; print('cannot be held (length of the answer grows with a value):',len(out),out); print('undecided',[i for i in ALL if not J[i] and i not in out]); print('held by the present language, executed:',len(g),'of',len(J),'operations median',sorted(g)[len(g)//2],'min',min(g),'max',max(g))
