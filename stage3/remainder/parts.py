"""The parts behind one interface. A question = inputs, wanted outputs on some of them. Hidden answers never enter this file."""
import ctypes as ct,numpy as np,os; H=os.path.dirname(os.path.abspath(__file__)); L=ct.CDLL(H+"/eng/base.so"); L.cpu.restype=ct.c_double; L.bits.restype=ct.c_double; L.bits.argtypes=[ct.c_int]
IP=ct.POINTER(ct.c_int); L.table.argtypes=[ct.c_int,ct.c_int,IP,ct.c_double,ct.c_int,ct.c_void_p]; L.old.argtypes=[ct.c_int,IP,ct.c_double,ct.c_int,ct.c_int,IP,ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_void_p,ct.c_void_p,ct.c_void_p]; L.join.argtypes=[ct.c_char]+[ct.c_int]*4+[ct.c_double]; L.runs.argtypes=[ct.c_int,ct.c_int,IP,IP,ct.c_int]; L.text.argtypes=[ct.c_int,ct.c_char_p,ct.c_int]; L.lop.argtypes=[ct.c_int,ct.c_int,IP,IP]
cpu=L.cpu
def flat(ls): a=[]; [a.extend((len(x),*x)) for x in ls]; return (ct.c_int*max(1,len(a)))(*a)
def table(X,Y,tl,yes=False):
    """X: inputs, the first len(Y) of them with a wanted output -> (node or None, state 1 said / 0 nothing / -2 two equal laws disagree / -3 law not shorter than its evidence, bits)"""
    i=(ct.c_double*4)(); r=L.table(len(X),len(Y),flat(list(X)+list(Y)),tl,int(yes),i); return (r if r>=0 else None),(1 if r>=0 else 0 if r==-1 else int(i[2])),i[0]
_n=(ct.c_int*3000)(); _m=(ct.c_ulonglong*3000)(); _r=(ct.c_int*3000)(); _h=(ct.c_int*64)()
def old(X,Y,tl,fold=False,extra=(),maxp=0):
    i=(ct.c_double*4)(); r=L.old(len(Y),flat(list(X[:len(Y)])+list(Y)),tl,int(fold),len(extra),(ct.c_int*max(1,len(extra)))(*extra),maxp,_n,_m,_r,i,_h); k=int(i[3])
    return (r if r>=0 else None),[(_n[j],_m[j],_r[j]) for j in range(k)],(list(_h[:len(Y)]),int(i[2]))
_o=(ct.c_int*400000)()
def runs(node,X):
    u=L.runs(node,len(X),flat(X),_o,400000); out=[]; k=0
    if u<0: return [None]*len(X)
    for _ in X:
        n=_o[k]; k+=1
        if n<0: out.append(None)
        else: out.append(tuple(_o[k:k+n])); k+=n
    return out
def join(k,a,b=-1,c=-1,o=0,bits=0.): return L.join(k.encode(),a,b,c,o,bits)
def say(node): b=ct.create_string_buffer(4000); L.text(node,b,4000); return b.value.decode()
L.pack.argtypes=[ct.c_int,ct.c_char_p,ct.c_int]; L.unpack.argtypes=[ct.c_char_p]
def pack(node): b=ct.create_string_buffer(200000); assert L.pack(node,b,200000)>0; return b.value.decode()
def unpack(s): return L.unpack(s.encode())
OPS="xs rev sort tail init evens odds rotl rotr dup dedup head last cat il".split()
def lop(o,x): z=(ct.c_int*(2*len(x)+2))(); n=L.lop(OPS.index(o),len(x),(ct.c_int*max(1,len(x)))(*x),z); return tuple(z[:n])
def tasks(f):
    """-> {name: (32 inputs, 16 shown outputs)}, and the hidden outputs apart, for the judge only"""
    T,J={},{}; L_=open(f).read().split("\n"); i=0
    while i<len(L_) and L_[i]:
        n,k=L_[i].split(); k=int(k); X,Y=[],[]
        for l in L_[i+1:i+1+k]: a=list(map(int,l.split())); X.append(tuple(a[1:1+a[0]])); Y.append(tuple(a[2+a[0]:]))
        T[n]=(X,Y[:16]); J[n]=Y[16:]; i+=1+k
    return T,J
