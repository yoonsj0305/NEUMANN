"""Nine real external failures of the engine, one per kind (the first of its kind whose definition is complete in its own name and can be checked within 10^8 cells),
plus the first one that really needs primes. Written by hand with the existing abilities only and run: does the definition reproduce every listed term?"""
import sys,json
from columns import *
sys.path.insert(0,'../extfail')
from laws import entry
P={}
R=lambda c,a: rd(c,a)
def cells(L,n): return sum(max(1,L(i)) for i in range(n+1))
ISQ=lambda N: ('isq', R('isq',t-1)+mn(1,t)*le(sq(R('isq',t-1)+1),t), N)                        # floor of the square root, by self-reference
TRI=lambda N: ('tri', R('tri',t-1)+mn(1,t)*le((R('tri',t-1)+1)*(R('tri',t-1)+2)//2,t), N)          # diagonal of a pair index
pair=lambda a,b: (w(a)+b)*(w(a)+b+1)//2+b
# 1 cellular automaton: cells of row r, position p at index r*r+p
def ca():
    n=50; N=(n+1)**2; r=R('isq',t); p=t-sq(r); q=r-1
    cell=lambda d: le(d,p)*le(p-d,q+q)*R('ca',mn(sq(q)+(p-d),t-1))
    a,b,c_=cell(2),cell(1),cell(0)
    cols=[ISQ(N),('ca', eq(t,0)+lt(0,t)*(mx(b,c_)-a*(b*c_)), N)]
    W,ans=walk('w',lambda m: w(m)+w(m)+1,lambda m,j: 1-R('ca',sq(m)+j),n,N); return cols+W,ans(t)
P['A265322']=('세포 자동자',ca)
# 2 counting matrices: a,b,c,d in 0..n with ad-bc = +-1
def mat():
    n=30; L=lambda m: sq(sq(w(m)+1))
    def h(m,j): b=m+1; x,y,z,u=j%b,j//b%b,j//b//b%b,j//b//b//b; return eq((x*u-y*z)+(y*z-x*u),1)
    W,ans=walk('w',L,h,n,cells(lambda i:(i+1)**4,n)); return W,ans(t)
P['A210000']=('행렬·분할·경로 세기',mat)
# 3 steps to 0 of x -> x - (digit sum in factorial base)
def fac():
    N=200; W,ans=walk('w',lambda m: 6*mn(1,w(m)+1),lambda m,j: m//R('f',j+1)%(j+2),N,6*(N+1))
    return [('f',eq(t,0)+t*R('f',t-1),9)]+W+[('s',mn(1,t)*(R('s',t-mx(1,ans(t)))+1),N)],R('s',t)
P['A219652']=('정수론(이름의 분류)',fac)
def member_list(cols,cnt,k,c0,M):
    """n-th member of a set from its counting column. nxt(m) = the next member after m, where a bound k*m+c0 on the distance is proved; then y(n) = nxt(y(n-1)):
    a function found once is applied to its own result."""
    W,ans=walk('g',lambda m: k*w(m)+c0,lambda m,j: eq(R(cnt,m+j+1)-R(cnt,m),0),M,cells(lambda i:k*i+c0,M))
    return cols+W+[('nxt',t+1+ans(t),M),('y',mn(1,t)*R('nxt',R('y',t-1)),0)]
def fixn(cols,n): return [(a,b,n+1 if a=='y' else N) for a,b,N in cols]
# 4 numbers with fewer rises than falls in base 13: with m also 13m has the property (13 for m=0), so the next member after m>0 is at most 13m
def rises():
    M=260; r=lambda nm,f: (nm, R(nm,t//13)+lt(12,t)*f(t%13,t//13%13), 13*M+20)
    cols=[r('up',lambda d,e: lt(e,d)),r('dn',lambda d,e: lt(d,e)),('cnt',R('cnt',t-1)+lt(R('up',t),R('dn',t)),13*M+20)]
    return fixn(member_list(cols,'cnt',12,14,M),64),R('y',t)
P['A296752']=('자릿수',rises)
# 5 powers p^e with e>=2; between m and 4m there is the square of a prime (Bertrand)
def pp():
    M=1900; Z=4*M+6; r=lambda m:int(m**.5)
    W,d=walk('w',lambda m: R('isq',m),lambda m,j: eq(m%(j+2),0)*lt(j+2,m),Z-1,cells(r,Z-1))
    V,o=walk('v',lambda m: w(m)+1,lambda m,j: R('pr',j)*eq(m%mx(j,1),0),Z-1,cells(lambda i:i+1,Z-1))
    cols=[ISQ(Z)]+W+[('pr',lt(1,t)*eq(d(t),0),Z)]+V+[('cnt',R('cnt',t-1)+eq(o(t),1)*eq(R('pr',t),0),Z)]
    return fixn(member_list(cols,'cnt',3,4,M),30),R('y',t)
P['A246547']=('소수',pp)
# 6 triples with 2w^3 < x^3+y^3
cube=lambda a: w(a)*sq(a)
def tri3():
    n=40; h=lambda m,j: lt(2*cube(j%mx(m,1)+1),cube(j//mx(m,1)%mx(m,1)+1)+cube(j//mx(m,1)//mx(m,1)+1)); W,ans=walk('w',cube,h,n,cells(lambda i:i**3,n)); return W,ans(t)
P['A211801']=('그 밖(순서쌍 세기)',tri3)
# 7 obtuse triangles with integer sides at most n
def obt():
    n=40
    def h(m,j): k=mx(m,1); a,b,c_=j%k+1,j//k%k+1,j//k//k+1; return le(a,b)*le(b,c_)*lt(c_,a+b)*lt(sq(a)+sq(b),sq(c_))
    W,ans=walk('w',cube,h,n,cells(lambda i:i**3,n)); return W,ans(t)
P['A247587']=('기하',obt)
# 8 partial sums of A(x) = prod (1+x^k)^k: m*a(m) = sum_{k=1..m} c(k) a(m-k), c(k) = sum_{d|k} (-1)^(k/d+1) d^2 > 0. The column S reads its own finished rows: a(m) = S(end of row m)/m
def gf():
    n=30; tr=cells(lambda i:i,n)
    U,cp=walk('p',lambda k:w(k),lambda k,j: eq(k%(j+1),0)*(k//(j+1)%2)*sq(j+1),n,tr); V,cn=walk('m',lambda k:w(k),lambda k,j: eq(k%(j+1),0)*(1-k//(j+1)%2)*sq(j+1),n,tr)
    r=R('prow',t); j=t-R('poff',r); a=lambda m,guard: eq(m,0)+lt(0,m)*(R('S',guard(R('poff',w(m)+1)-1))//mx(m,1))
    S=('S',lt(0,j)*R('S',t-1)+lt(0,r)*(cp(j+1)-cn(j+1))*a(r-(j+1),lambda q: mn(q,t-1)),tr)
    W,ans=walk('w',lambda q: w(q)+1,lambda q,k: a(k,lambda q: q),n,cells(lambda i:i+1,n)); return U+V+[S]+W,ans(t)
P['A302832']=('생성함수',gf)
# 9 losing positions of Nim with four piles and at most 2n objects
def nim():
    n=30; N=(260*261)//2; d=R('tri',t); b=t-d*(d+1)//2; a=d-b
    X=('xor',mn(1,t)*(2*R('xor',mn(pair(a//2,b//2),t-1))+(a+b)%2),N); x=lambda p,q: R('xor',pair(p,q)); L=lambda m: cube(m+m+1)
    def h(m,j): k=m+m+1; a_,b_,c_=j%k,j//k%k,j//k//k; return le(a_+b_+c_+x(x(a_,b_),c_),m+m)
    W,ans=walk('w',L,h,n,cells(lambda i:(2*i+1)**3,n)); return [TRI(N),X]+W,ans(t)
P['A237686']=('놀이·위치',nim)
# 10 floor(3n log(3n)): log m = sum of 2 atanh(1/(2m-1)), 16 terms each, 12 decimals (checked for the listed range only, not for all n)
def log3():
    S=10**12; M=200; m=t//16; i=t%16; o=2*mx(m,1)-1
    return [('q',eq(i,0)*(w(2*S)//o)+lt(0,i)*(R('q',t-1)//sq(o)),16*M),('ln',R('ln',t-1)+lt(1,m)*(R('q',t)//(2*i+1)),16*M)],3*t*R('ln',16*(3*t)+15)//S
P['A212456']=('무리수',log3)
SHOW={'A265322':50,'A210000':30,'A219652':150,'A296752':64,'A246547':30,'A211801':40,'A247587':40,'A302832':30,'A237686':30,'A212456':60}
if __name__=='__main__':
    out={}
    for a in P:
        e=entry(a); cols,o=P[a][1](); n=min(len(e['v']),SHOW[a]); v=run(cols,o,(e['off'],e['off']+n)); out[a]=dict(kind=P[a][0],name=e['N'],terms=n,equal=v==e['v'][:n],**cost(cols,o)); print(a,out[a],'' if v==e['v'][:n] else (v[:12],e['v'][:12]),flush=True)
    json.dump(out,open('failures.json','w'),ensure_ascii=False,indent=1)
