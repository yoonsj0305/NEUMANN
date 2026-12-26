import sys
sys.argv=['x']; exec(open('/home/claude/abs2/more320.py').read().split('def main(')[0])
H,P,V,T=layered('ABSVAL-DEV-320|H1','H',320,120)
for ns in ((20,40,80),(10,20,40,80)):
    sn,_=stream(P[:80],L.form,ns); lg=sn[80]['lang']; n=0
    for o in V: E.MEMO.clear(); r,_=E.attempt(o,lg,1.0); n+=r['p']==T[o['id']]['judged']
    print('formation after',ns,'solved',n,'concepts',len(lg.c))
