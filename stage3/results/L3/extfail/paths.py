"""Where things are. Unpack abs/runs.tar.gz and sep/runs.tar.gz first (they hold the recorded runs) and point the two variables at them.
OEIS: github.com/oeis/oeisdata at f18a7c94008e535ffaad9ba958205dc95e3faf75, directory seq/."""
import os
HERE=os.path.dirname(os.path.abspath(__file__)); L3=os.path.dirname(HERE)+'/'; STAGE3=os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
ABS_RUNS=os.environ.get('ABS_RUNS','/tmp/extfail/abs/runs')+'/'; SEP_RUNS=os.environ.get('SEP_RUNS','/tmp/extfail/sep/runs')+'/'; OEIS=os.environ.get('OEIS_SEQ','/tmp/extfail/oeis/seq')
def load(name):
    import json,gzip
    p=HERE+'/'+name
    return json.load(open(p)) if os.path.exists(p) else json.load(gzip.open(p+'.gz','rt'))
