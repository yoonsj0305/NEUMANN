import json,collections,sys
K=json.load(open("kind.json")); C={a:r for a,r in json.load(open("cmp_SEP.json"))}; D=json.load(open("replace.json"))
sys.path.insert(0,"."); import b8,a6,math; from a7sig import sig; X=b8.X
def leaves(t): return [t] if isinstance(t,str) else [z for u in t[1:] for z in leaves(u)]
T=collections.defaultdict(collections.Counter); inv=collections.Counter(); ex=collections.defaultdict(list)
for a,k in K.items():
    off,v=b8.IT[a][1],b8.IT[a][2]; sh,jd=v[:16],v[16:30]
    for i,(b,q,iv,s,w) in enumerate(sorted(a6.tables(off,sh),key=lambda z:sig(z[4]))[:10]):
        z=a6.smallest(off+s,w,3,14)
        if z is None or z[3] is None: continue
        t=X.layers(off+s,w)[z[1]]; e=[t[n] for n in sorted(t) if n-3 in t]
        if sig(e)*len(e)>math.log2(b8.NUM3[min(3,X.ops(z[2]))]*3*(i+1))+5:
            self_=any(l[0]=="r" for l in leaves(z[2])) or z[1]>0; T[k.split(":")[0]]["new table reads itself" if self_ else "it does not"]+=1; inv[iv+(" farther value" if isinstance(q,int) else "")]+=1; ex[k.split(":")[0]].append((a,str(q),iv,z[1],str(z[2]))); break
for k in T: print(k,dict(T[k]))
print(inv)
for k in ("range","length"): print(k,*ex[k][:7],sep="\n   ")
