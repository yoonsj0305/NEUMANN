"""All results in one page, from the raw files: python3 test/summary.py [run folder]"""
import sys,os,json,glob,numpy as np; R=sys.argv[1] if len(sys.argv)>1 else os.path.dirname(os.path.abspath(__file__))+"/../run"; J=lambda f:json.load(open(f"{R}/{f}.json")) if os.path.exists(f"{R}/{f}.json") else None; med=lambda v:float(np.median(v)) if len(v) else float("nan")
print("published laws: exact = unseen rows missed by < 1e-12 of their spread; beyond = rows up to 30 % outside the bounds, < 1e-9")
for f in sorted(glob.glob(f"{R}/laws_*.json")):
    O=json.load(open(f)); e=[o["unseen"]<1e-12 for o in O]; c=[o["cpu"] for o in O]; S={"found","searched","surface","new curve"}; print(f"  {os.path.basename(f)[5:-5]:18s} exact {sum(e):2d} of {len(O)}, beyond {sum(o['beyond']<1e-9 for o in O):2d}, CPU {sum(c):7.1f} s (median {med(c):5.2f}), of it for the exact ones {sum(a for a,b in zip(c,e) if b):6.1f} s; without any search {sum(b and not S&set(o['how']) for b,o in zip(e,O))}; whole law recalled {sum('law known' in o['how'] for o in O)}")
for f_ in("changes","changes_062","changes_063","changes_064"):
    O=J(f_)
    if not O: continue
    ok=[o for o in O if o["text"]]; print(f"law of changes ({f_}): found {len(ok)} of {len(O)} times, always {set(o['text'] for o in ok)}; CPU median {med([o['cpu'] for o in O]):.1f} s, all {sum(o['cpu'] for o in O):.0f} s; missed on unseen wholes at most {max(o['missed'][k] for o in ok for k in('frames','nets')):.0e}, on nets that bend {med([o['missed']['curved nets'] for o in ok]):.2f}")
for name in("wholes","wholes_061","wholes_061_grown","wholes_061_anew","wholes_062_anew","wholes_062_grown","wholes_064_grown","wholes_065_anew","wholes_065_known"):
    O=J(name)
    if not O: continue
    print(name)
    for k in("gas","frame","water"):
        P=[o for o in O if o["what"].startswith(k)]; K=[o for o in P if o["how"]=="known"]; p=lambda w,g:[g(o["p5 "+w]) for o in K if o["p5 "+w]["cpu"]]
        if not K: print(f"{k:5s} learned anew each time: settled {sum(o['settled'] for o in P)} of {len(P)}, CPU {[round(o['cpu'],1) for o in P]} (prototype 5: {[round(o['p5 whole']['cpu'] or 0,1) for o in P]}); unseen changes missed by {[float('%.2g'%o['unseen'][1]) for o in P]} (prototype 5: {[float('%.2g'%(o['p5 whole']['unseen'] or [0,0])[1]) for o in P]})"); continue
        print(f"{k:5s} seen from outside: first learned in {[round(o['cpu'],1) for o in P if o['how']!='known']} s; then known {len(K)} times: settled {sum(o['settled'] for o in K)}, CPU median {med([o['cpu'] for o in K]):.1f} s (prototype 5: anew {med(p('whole',lambda z:z['cpu'])):.1f}, recalled {med(p('recall',lambda z:z['cpu'])):.1f}); unseen changes missed by {med([o['unseen'][1] for o in K]):.2g} (prototype 5: anew {med(p('whole',lambda z:z['unseen'][1])):.2g}; the textbook's law with every part adjusted {med([o['textbook'][1] for o in K if o['textbook']]):.2g}; nothing foreseen {med([o['unseen'][3] for o in K]):.2g})")
for O in filter(None,(J("cross_among"),J("cross_among_062"),J("cross_among_064"))):
    P=O[1:]; print(f"a plumber's table (other names, units, order) among {O[0]['laws']} laws -> networks, never having seen a whole: recognised as that law {sum(o['first']=="a plumber's table" for o in P)} of {len(P)}, settled {sum(o['settled'] for o in P)}, CPU {[round(o['cpu'],1) for o in P]}, unseen changes missed by {[round(o['unseen'][1],4) for o in P]} m (nothing foreseen {med([o['unseen'][3] for o in P]):.2g})")
O=J("cross")
if O:
    P=[o for o in O if o["what"].startswith("water")]; print(f"a table of single pipes ({O[0]['cpu']:.2f} CPU s) -> {len(P)} water networks: settled {sum(o['settled'] for o in P)}, CPU {[round(o['cpu'],1) for o in P]}, unseen changes missed by {med([o['unseen'][1] for o in P]):.2g} m")
    for o in O:
        if "who" in o: print(f"  {o['what']:26s} {o['who']:16s} unseen miss median {med(o['unseen']):.1e} worst {max(o['unseen']):.1e} CPU {np.mean(o['cpu']):.1f} s")
O=J("words")
if O:
    for w in ("one after another","alone","never met it","met it once","slept on it"): P=[o for o in O if o["who"]==w]; print(f"  curves without a formula, {w:18s}: missed at most {max(o['unseen'] for o in P):.0e}, CPU {sum(o['cpu'] for o in P):.1f} s for {len(P)}")
O=J("known")
if O: [print("  map",{k:(round(v,3) if isinstance(v,float) else v) for k,v in o.items()}) for o in O["curves"]]; [print("  laws",{k:(round(v,1) if isinstance(v,float) else v) for k,v in o.items()}) for o in O["laws"]]
for f in sorted(glob.glob(f"{R}/bench_*.json")): n=os.path.basename(f); q=f"{R}/../../prototype5/run/{n.replace('_061','').replace('_062','')}"; a,b=json.load(open(f)),json.load(open(q)); print(f"  {n[6:-5]:9s}",{k:round(v["price"],4) for k,v in a.items()},"prototype 5",{k:round(b[k]["price"],4) for k in a if k in b},"rivals",{w:round(min(v["price"] for k,v in b.items() if k.startswith(w+" ")),4) for w in("hand","genes","anneal") if any(k.startswith(w+" ") for k in b)})
for f in("records_dev","records_later","records_062_dev","records_062_later","records_last","records_063_dev","records_063_later","records_063_last","records_final","records_064_dev","records_064_later","records_064_last","records_064_final","records_065_dev","records_065_later","records_065_last","records_065_final"):
    O=J(f)
    if O: print(f"{f}: {len(O)} systems, one record each: called a law and retold {sum(o['law'] and o['retold']<1e-9 for o in O)}, also right on another run {sum(o['law'] and o['elsewhere']<1e-9 for o in O)}, CPU {sum(o['cpu'] for o in O):.1f} s (median {med([o['cpu'] for o in O]):.1f}); others: {[(o['what'],o['law'],float('%.0e'%o['retold']),float('%.0e'%o['elsewhere'])) for o in O if not(o['law'] and o['elsewhere']<1e-9)]}")
