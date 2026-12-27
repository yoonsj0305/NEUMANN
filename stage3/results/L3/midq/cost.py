"""How far is the present search from the shortest hand-made folds? python3 cost.py > cost.txt
Runs only the frozen engine's own fold search with its size limit set to 1, 2, 3 (no change of the engine), and checks hand-made folds of 9-10 operations."""
import sys,time; sys.path.insert(0,'../../..'); import l3lst as L; from defs import ex
def drop(d): return ('tail',('tail',('cat',('dedup',('cons',d,('cons','1','nil'))),('cons','h','Y'))))
H=dict(c074=drop(('sub','1',('sub','h','7'))),c099=drop(('sub','1',('sub','h',('sq','7')))),c167=drop(('min','1',('mod','h','3'))))
for i,R in H.items():
    E=ex(i); print(i,'hand-made fold right on',sum(L.run_fold(R,x,{},())==y for x,y in E),'/ 32, operations',L.nops(R)); t=[]
    for m in(1,2,3):
        a=time.process_time(); r=L.fold(E[:16],a+400,{},m); t.append(time.process_time()-a); print('   engine search up to',m,'operations:',r,round(t[-1],2),'CPU s',flush=True)
    g=t[2]/t[1]; print('   growth per operation',round(g,1),'-> up to',L.nops(R),'operations about',f'{t[2]*g**(L.nops(R)-3)/3.15e7:.1e}','CPU years [estimate]')
