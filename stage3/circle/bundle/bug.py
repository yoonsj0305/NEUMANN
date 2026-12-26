"""Was the made operation still there in the second pass of after.py?"""
import sys,os; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__))+"/.."]
from form import *; from learn import own_machine
r=random.Random(1); m=own_machine(r); made(m); install(); X=questions("bug"); o=np.empty(8,np.int32)
def there(): row=I32([vid(m(x)) for x in B.X]); return int(L.onshelf(P(row),P(o),8))
B=Bench(X); print("after install() and then Bench(), as after.py did it: programs that say the made operation",there())
L.clearlaws(); L.clearrules(); install(); L.shelf(100000,8); print("with the operation really in the language",there())
