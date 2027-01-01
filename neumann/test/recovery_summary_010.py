from summary_010 import *
for k in ['original','nonet','guard']:
    R=lines('recover_'+k)
    assert len(R)==92
    print(k,stats(R,lines('cold?')),sum(r.get('back',False) for r in R))
