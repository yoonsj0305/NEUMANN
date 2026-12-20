import json,pathlib
P=pathlib.Path(__file__).resolve().parent
data=json.loads((P.parent/'frozen/stage3/results/L3/ar58/streams.json').read_text())['REL']
arms={}
for arm in ('KEEP','RESET','STD','HUMAN'):
    rows=[json.loads(l) for l in (P/'runs'/f'{arm}.jsonl').read_text().splitlines()]
    assert len(rows)==len(data)==75
    for r,t in zip(rows,data):
        assert r['id']==t['id'] and r['i']==len([a for a in rows if a['i']<r['i']])
        r['verdict']='UNSOLVED' if r['pred'] is None else 'VERIFIED' if r['pred']==t['terms'][16:30] else 'WRONG'
    arms[arm]=rows
def S(rows):
    c=sum(r['verdict']=='VERIFIED' for r in rows)
    return dict(n=len(rows),correct=c,wrong=sum(r['verdict']=='WRONG' for r in rows),cpu=sum(r['cpu'] for r in rows),
                search_cpu=sum(r['search_cpu'] for r in rows),unsolved=sum(r['verdict']=='UNSOLVED' for r in rows),
                library=rows[-1]['library'])
def compare(a,b):
    common=[(x,y) for x,y in zip(a,b) if x['verdict']==y['verdict']=='VERIFIED']
    return dict(keep=S(a),reset=S(b),common=len(common),common_cpu_keep=sum(x['cpu'] for x,y in common),
                common_cpu_reset=sum(y['cpu'] for x,y in common),
                keep_only=[x['id'] for x,y in zip(a,b) if x['verdict']=='VERIFIED' and y['verdict']!='VERIFIED'],
                lost=[x['id'] for x,y in zip(a,b) if y['verdict']=='VERIFIED' and x['verdict']!='VERIFIED'],
                newly_wrong=[x['id'] for x,y in zip(a,b) if x['verdict']=='WRONG' and y['verdict']!='WRONG'])
totals={a:S(rows)|json.loads((P/'runs'/f'{a}_process.json').read_text()) for a,rows in arms.items()}
overall=compare(arms['KEEP'],arms['RESET'])
blocks=[compare(arms['KEEP'][i:i+15],arms['RESET'][i:i+15]) for i in range(0,75,15)]
late_ok=[b['keep']['correct']>=b['reset']['correct'] and b['keep']['wrong']<=b['reset']['wrong'] and b['keep']['cpu']<=b['reset']['cpu'] and b['common']>0 and b['common_cpu_keep']<=b['common_cpu_reset'] for b in blocks[2:]]
global_ok=not overall['lost'] and not overall['newly_wrong'] and overall['keep']['correct']>=overall['reset']['correct'] and overall['keep']['wrong']<=overall['reset']['wrong'] and totals['KEEP']['process_cpu']<=totals['RESET']['process_cpu'] and overall['common']>0 and overall['common_cpu_keep']<overall['common_cpu_reset']
report=dict(totals=totals,overall=overall,blocks=blocks,global_ok=global_ok,late_ok=late_ok,answer_yes=global_ok and all(late_ok) and any(b['keep']['cpu']<b['reset']['cpu'] for b in blocks[2:]))
(P/'summary.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
