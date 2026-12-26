#!/bin/bash
cd /home/claude/neumann/stage3
O=results/L3/ar59/runs
mkdir -p $O
r() { [ -f $O/${1}_${2}.json ] || python3 l3p2.py run $1 $2 $O $3 > $O/${1}_${2}.log 2>&1; }
B() { python3 -c "
import json;d=json.load(open('$O/${1}_POOL.json'));rows=d['rows']
ex=sum(r['acq_cpu'] for r in rows);n=sum(1 for r in rows if r['verdict']=='UNSOLVED')
print(round(ex/max(1,n),3))"; }
(r REL59 POOL; r REL59 SOLO_EQ $(B REL59); r REL59 RETAIN; r REL59 NORETAIN; r REL59 GATED; r UNREL59 POOL; r UNREL59 NORETAIN) &
(r HID59 POOL; r HID59 SOLO_EQ $(B HID59); r HID59 RETAIN; r HID59 NORETAIN; r HID59 SOLO_PER; r REL59 SOLO_PER; r UNREL59 RETAIN) &
wait; echo done
