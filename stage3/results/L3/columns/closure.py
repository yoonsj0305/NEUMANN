"""Summary of raw.cpp / raw_f.cpp: failed problems closed by the 16 shown terms of another problem at a shrinking address, matches in which the partner is idle removed, against the same reading of the problem itself."""
import collections,re,gzip,os
open_=open
def open(f): return open_(f) if os.path.exists(f) else gzip.open(f+'.gz','rt')     # targets.txt comes from prep.py
def rd(f):
    d=collections.defaultdict(list)
    for l in open(f):
        m=re.match(r'(\S+) (\d) (\S+) (\d)(\d) at \(x([+-]\d+)\)/(\d) size (\d) (\S+) (\w+)',l)
        if m: d[m[1]].append((int(m[8]),m[3],m[6]+'/'+m[7],m[9],m[10]))
    return d
P,S=rd('partner.txt'),rd('self.txt'); alone={l.split()[1] for l in open('addr.txt') if l.startswith('0 ')}   # closed by reading only itself at a computed address (addr.cpp)
c=collections.Counter(); show=[]
for a in P:
    k=min(z[0] for z in P[a]); best=[z for z in P[a] if z[0]==k]; ok=sum(z[4]=='RIGHT' for z in best); own=a in alone or any(z[4]=='RIGHT' for z in S.get(a,[]))
    kind='closed by itself as well' if own else 'every shortest match right' if ok==len(best) else 'shortest matches disagree with each other or are partly wrong' if ok or any(z[4]=='RIGHT' for z in P[a]) else 'only wrong matches'
    c[kind]+=1
    if kind=='every shortest match right': show.append((a,sorted({z[1] for z in best}),best[0][2:4]))
print('failed problems with a match on the 16 shown terms in which the partner matters:',len(P)); [print('  ',k,v) for k,v in c.most_common()]; [print('     ',*z) for z in show]
d=collections.defaultdict(lambda:[0,0,0,0])
for l in open('pairs.txt'):
    p=l.split(); z=d[tuple(sorted((p[0],p[2])))]; z[p[-1]=='wrong']+=1
T={x.split()[0]:x.split()[2:4] for x in open('targets.txt') if len(x.split())>3}; n=sum(v[0]=='0' for v in T.values())
print(f'two problems merged into one column (even places, odd places), law of at most 2 operations on 32 shown terms, 28 judged; pairs of failed problems: {n*(n-1)//2}')
for k,v in sorted(d.items()):
    print('  ',*k,'formulas right',v[0],'wrong',v[1],'| engine at 20 s:',*['solved' if T[a][0]=='1' else 'failed at every budget and arm' if T[a][1]=='0' else 'failed' for a in k],'| closed alone at a computed address:',*[a in alone for a in k])
