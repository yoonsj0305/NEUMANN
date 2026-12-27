import json
R=[json.load(open(f'/home/claude/evid/out/dose_H{g}.json')) for g in range(1,6)]; print('base',[r['base'] for r in R],'unsolved',[r['unsolved'] for r in R],'cpu/attempt',[round(r['cpu per unsolved attempt'],3) for r in R],'nominal/attempt',[round(r['nominal per unsolved attempt'],1) for r in R])
for k in ('4','8','12','16','all'):
    J=range(3 if k!='all' else 1); d=[sum(r['res'][f'{k}|{j}'][0]-r['base'] for j in J)/len(J) for r in R]; print(k,'gain per world',[round(x,1) for x in d],'mean %p',round(sum(d)/5/1.2,1))
