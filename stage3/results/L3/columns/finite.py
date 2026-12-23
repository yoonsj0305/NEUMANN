"""A finite table can always be written: one term over x and the engine's operations that lists the values, built and executed for every external problem the engine
failed (30 terms each). So 'no term was found' and even 'no term up to size s exists' never prove that a table cannot be expressed. The size of that list is also the
price any real law has to beat."""
import sys,json,gzip,statistics as st
sys.path.insert(0,'../extfail')
from linear import const,ops,ev,Big
from solved import *
from paths import *
def listing(off,v):                                        # sum of value * [x = k]
    t=None
    for k,y in enumerate(v):
        if y==0: continue
        d=('add',('sub','x',const(off+k)),('sub',const(off+k),'x')) if off+k else 'x'; p=('mul',const(y),('sub',const(1),d)); t=p if t is None else ('add',t,p)
    return t or const(0)
if __name__=='__main__':
    f=json.load(gzip.open(B+'fit.json.gz')); O={o['id']:(g,o) for g in f if g[0]=='E' for o in f[g]['eval']}; s16=[]; s30=[]; ok=0; bits=[]
    I=[a for a in O if a not in RES]
    for a in I:
        g,o=O[a]; v=o['fit']+tr[g]['problems'][a]['judged']; t=listing(o['offset'],v); r=True
        for j,y in enumerate(v):
            try: r&=ev(t,{'x':o['offset']+j})==y
            except Big: r=False
        ok+=r; s30.append(ops(t)); s16.append(ops(listing(o['offset'],o['fit']))); bits.append(sum(z.bit_length() for z in o['fit']))
    print(f'failed problems {len(I)}, listed exactly by one executed term {ok}; operations for 30 terms: median {st.median(s30)}; for the 16 shown: median {st.median(s16)}; bits in the 16 shown values: median {st.median(bits)}, 90% below {sorted(bits)[int(.9*len(bits))]}')
