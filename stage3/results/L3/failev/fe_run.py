"""Learner side of FAILEV (results/L3/FAILEV_CONTRACT.md). Reads <dir>/<world>_fit.json only (16 shown terms); it never opens a truth file. No operation, module, score or threshold is
added: the program only calls the frozen solver (abs_enum.attempt, the copy with wider concept numbers) and the frozen formation rule (abs_lang.form).
  start   <dir> <world>           learn the 80 problems as ABS does; state all arms start from
  resolve <dir> <world> <source>  every problem the learner of <source> left without an answer, once with each own candidate added to the own library, 20 s (source = world: arm F; else arm X)
  more    <dir> <world> <count>   arm S+: further problems from the 81st on with the own library until <count> are answered
  long    <dir> <world>           reference: the unanswered problems without a candidate, 16 times the budget
  use     <dir> <world> <arm>     add the arm's solutions to the own ones, run the formation rule once, solve the 120 evaluation problems at 20 s
  deep    <dir> <world>           comparison at equal quality: the evaluation problems with the own library at 2, 4, 8, 16 times the budget
Two ledgers: operation applications (x k = CPU s equivalent, the unit of all budgets) and measured CPU s, for every step, failures included. Finished parts are kept, so an interrupted run continues."""
import sys,os,json,time,inspect
S3=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..')); sys.path.insert(0,S3)
import abs_enum_wide as E, abs_lang as L; sys.modules['abs_enum']=E
NS=(10,20,40,80)
_a,_b=inspect.getsource(L.form).split("    E = [[s.edges(c) for s in S] for c in C]\n"); _n=dict(vars(L)); exec(_a.replace("def form(sols, kmax=6, detail=None):","def pool(sols, kmax=6):")+"    return C\n",_n)
pool=_n['pool']                                             # the candidate half of the formation rule, taken from its source; nothing changed
tt=lambda t:t if isinstance(t,str) else tuple(tt(x) for x in t)
con=lambda C:[{'arity':c['arity'],'body':tt(c['body'])} for c in C]
pack=lambda s:{'term':s[0],'obs':{k:list(v) for k,v in s[1].items()}}
sol=lambda p:L.Solution(tt(p['term']),{k:tuple(v) for k,v in p['obs'].items()})
def rd(f): return json.load(open(f))
def wr(f,x): json.dump(x,open(f+'.part','w')); os.replace(f+'.part',f)
def attempt(o,lang,f=1.0): E.MEMO.clear(); return E.attempt(o,lang,f)
def start(d,w):
    lang,S,rows,U,cpu=L.Lang(),[],[],[],0.0; t0=time.process_time()
    for i,o in enumerate(rd(f'{d}/{w}_fit.json')['learn']):
        r,s=attempt(o,lang); rows.append({k:r[k] for k in('id','s','p','a')}); 
        if s: S.append(pack(s))
        if r['p'] is None: U.append(o)
        if i+1 in NS: c=time.process_time(); lang=L.form([sol(p) for p in S]); cpu+=time.process_time()-c
    wr(f'{d}/{w}_start.json',{'rows':rows,'solutions':S,'library':con(lang.c),'pool':con(pool([sol(p) for p in S])),'unanswered':U,'work':sum(r['a'] for r in rows),'form_cpu':cpu,'cpu':time.process_time()-t0})
def resolve(d,w,src,only=None):
    st=rd(f'{d}/{w}_start.json'); B=con(st['library']); known={L.PROBE.raw(c['body']) for c in B}; C=[c for c in con(st['pool']) if L.PROBE.raw(c['body']) not in known]; U=rd(f'{d}/{src}_start.json')['unanswered']; f=f'{d}/{w}_resolve_{src}.jsonl'
    done={json.loads(l)['id'] for l in open(f)} if os.path.exists(f) else set()
    for o in U if only is None else U[:only[0]]:
        if o['id'] in done: continue
        c0=time.process_time(); work=0; n=0; best=None
        for i,c in enumerate(C if only is None else C[:only[1]]):
            r,s=attempt(o,L.Lang(B+[c])); work+=r['a']
            if s is None: continue
            n+=1; k=(r['a'],L.ops(s[0]),repr(s[0]))        # least work, then fewest base operations, then spelling; whether it is right is not known here
            if best is None or k<best[0]: best=(k,i,r['p'],pack(s))
        with open(f,'a') as g: g.write(json.dumps({'id':o['id'],'trials':len(C) if only is None else only[1],'fits':n,'work':work,'cpu':round(time.process_time()-c0,2),'best':best and {'candidate':C[best[1]],'p':best[2],'solution':best[3],'work':best[0][0]}})+'\n')
def more(d,w,count):
    B=L.Lang(con(rd(f'{d}/{w}_start.json')['library'])); out,work,tried=[],0,0; t0=time.process_time()
    for o in rd(f'{d}/{w}_fit.json')['more']:
        if len(out)>=count: break
        r,s=attempt(o,B); work+=r['a']; tried+=1
        if s: out.append({'id':o['id'],'p':r['p'],'solution':pack(s)})
    wr(f'{d}/{w}_more.json',{'asked':count,'tried':tried,'work':work,'cpu':time.process_time()-t0,'found':out})
def long(d,w):
    st=rd(f'{d}/{w}_start.json'); B=L.Lang(con(st['library'])); out,work=[],0; t0=time.process_time()
    for o in st['unanswered']:
        r,s=attempt(o,B,16.0); work+=r['a']
        if s: out.append({'id':o['id'],'p':r['p'],'solution':pack(s)})
    wr(f'{d}/{w}_long.json',{'work':work,'cpu':time.process_time()-t0,'found':out})
def extra(d,w,arm):
    """the arm's added solutions and what they cost"""
    if arm=='S': return [],0,0.0
    if arm in('F','X','Flist'):
        import glob
        f=f'{d}/{w}_resolve_{w}.jsonl' if arm!='X' else [g for g in glob.glob(f'{d}/{w}_resolve_*.jsonl') if not g.endswith(f'_{w}.jsonl')][0]
        R=[json.loads(l) for l in open(f)]; return [r['best']['solution'] for r in R if r['best']],sum(r['work'] for r in R),sum(r['cpu'] for r in R)
    x=rd(f'{d}/{w}_{dict(Splus="more",Long="long")[arm]}.json'); return [r['solution'] for r in x['found']],x['work'],x['cpu']
def panel(P,lang,f=1.0):
    out=[]
    for o in P: c=time.process_time(); r,_=attempt(o,lang,f); out.append({'id':o['id'],'p':r['p'],'a':r['a'],'cpu':round(time.process_time()-c,4),'unk':r.get('unk')})
    return out
def use(d,w,arm):
    st=rd(f'{d}/{w}_start.json'); X,work,gcpu=extra(d,w,arm); S=[sol(p) for p in st['solutions']]+[sol(p) for p in X]; c=time.process_time()
    if arm=='S': lang=L.Lang(con(st['library']))
    elif arm=='Flist':                                      # reference: the finished candidate list frozen as well
        n2=dict(vars(L)); exec("def select(sols, C, detail=None):\n    S = [s for s in sols if ops(s.t) > 0]; cand = C\n    E = [[s.edges(c) for s in S] for c in C]\n"+_b,n2); lang=n2['select'](S,con(st['pool']))
    else: lang=L.form(S)
    cpu=time.process_time()-c; wr(f'{d}/{w}_use_{arm}.json',{'arm':arm,'added':len(X),'generation_work':work,'generation_cpu':gcpu,'form_cpu':cpu,'pool':con(pool(S)) if arm!='S' else con(st['pool']),'library':con(lang.c),'eval':panel(rd(f'{d}/{w}_fit.json')['eval'],lang)})
def deep(d,w):
    B=L.Lang(con(rd(f'{d}/{w}_start.json')['library'])); P=rd(f'{d}/{w}_fit.json')['eval']; f=f'{d}/{w}_deep.json'; out=rd(f) if os.path.exists(f) else {}
    for k in (2,4,8,16):
        if str(k) not in out: out[str(k)]=panel(P,B,float(k)); wr(f,out)
if __name__=='__main__':
    c,d,w=sys.argv[1:4]; a=sys.argv[4:]
    {'start':lambda:start(d,w),'resolve':lambda:resolve(d,w,a[0]),'smoke':lambda:resolve(d,w,a[0],(int(a[1]),int(a[2]))),'more':lambda:more(d,w,int(a[0])),'long':lambda:long(d,w),'use':lambda:use(d,w,a[0]),'deep':lambda:deep(d,w)}[c](); print(c,w,*a,flush=True)
