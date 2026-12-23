import json
R=[json.load(open(f'/home/claude/evid/out/ceil_H{g}.json')) for g in range(1,6)]; N=list(R[0]['res'])
for n in N:
    d=[r['res'][n]['v'].count('V')-r['res'][N[0]]['v'].count('V') for r in R]; print(f"{n:32s} solved {sum(r['res'][n]['v'].count('V') for r in R)} wrong {sum(r['res'][n]['v'].count('W') for r in R)} per world {d} hidden kept {sum(len(r['res'][n]['hidden']) for r in R)} concepts {[r['res'][n]['concepts'] for r in R]}")
