import sys; sys.path.insert(0,'/home/claude/neumann/stage3/neural')
from sense import *
for cpu in (15,40,120):
    set_lib([]); p,c,n,l=train(init(0),cpu,3); pickle.dump({'p':[np.asarray(a) for a in p],'cpu':c,'steps':n,'loss':l},open(f'/home/claude/nn/b{cpu}.pkl','wb')); print(cpu,round(c),n,round(l,4),flush=True)
