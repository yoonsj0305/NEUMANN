"""After far.py. The same count when a kept part must say something: at least two named variables or products, not only 'a sum of three things'. python3 content.py > content.txt"""
import sys; sys.argv=["x"]; src=open("far.py").read(); exec(src[:src.rindex('if __name__=="__main__"')])
_cuts=cuts
def cuts(t,k): return [c for c in _cuts(t,k)] if k<3 else [(f,n if sum(isinstance(x,str) and x not in(HOLE,"#") for x in subs(f))>=2 else 0) for f,n in _cuts(t,k)]
if __name__=="__main__":
    C=corpora()
    with Pool(2) as p:
        Z=[z for z in p.imap_unordered(run,[(C["dynamics"],160,s,ch,fa) for s in range(40) for ch in(False,True) for fa in(False,True)],4) if z]; Y=[z for z in p.imap_unordered(one,[(k,C[k],n,s,ch) for k,n in(("real sequences",80),("lists",80),("made/W1",160),("made/W2",160),("made/W3",160)) for s in range(12) for ch in(False,True)],4) if z]
    for fa in(False,True):
        a={z[2]:z for z in Z if z[3]==fa and not z[1]}; b={z[2]:z for z in Z if z[3]==fa and z[1]}; w=sorted(set(a)&set(b)); x=ci([a[i][4]-b[i][4] for i in w]); print(f"dynamics n=160 {'only far systems' if fa else 'all later systems'}: {x[0]:+.2f} bits beyond chance [{x[1]:+.2f}, {x[2]:+.2f}]")
    for k in("made","real sequences","lists"):
        a={(z[0],z[3]):z[5]-z[6] for z in Y if z[0].startswith(k) and not z[2]}; b={(z[0],z[3]):z[5]-z[6] for z in Y if z[0].startswith(k) and z[2]}; x=ci([a[i]-b[i] for i in set(a)&set(b)]); print(f"{k}: {x[0]:+.2f} [{x[1]:+.2f}, {x[2]:+.2f}]")
