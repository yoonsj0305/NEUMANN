"""Which formed columns appear in the answers of arm G (round 1), and in how many tasks. python3 columns.py > run1/columns.txt"""
import sys,re,collections; sys.argv=['t','run1']; exec(open('tally.py').read().split("if __name__")[0]); G=R['X']
def cols(s):
    o=set(); k=0
    for m in re.finditer(r'scan[01]\[',s):
        d=0
        for j in range(m.end()-1,len(s)):
            d+=(s[j]=='[')-(s[j]==']')
            if not d: o.add(s[m.start():j+1]); break
    return o
C=collections.defaultdict(list)
for i,r in G.items():
    if r['v']==1:
        for c in cols(r['law']): C[c].append(i)
print('distinct formed columns',len(C),'| in two or more tasks',sum(len(v)>1 for v in C.values()),'| answers with one',len({i for v in C.values() for i in v}))
for c,v in sorted(C.items(),key=lambda z:-len(z[1])): print(len(v),c,' '.join(v[:12]))
