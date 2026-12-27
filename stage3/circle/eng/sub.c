// The exact part of the loop: values, operations, the shelf of short programs, peeling one step, meeting the shelf, and checking a whole program on a problem's own answers.
// A state is a partly known function: for each of 85 places (lists of length <= 3) the set of values it may take (empty = not known).
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define W 128          // places: 85 lists of length <= 3 and 43 longer ones that every problem was asked
#define SHORT 85
#define ML 48
#define DOM 21845
#define SETCAP 64
#define NR 32             // operations the system has made for itself: rules, in slots 13..36
#define NU (13+NR)
#define NG 1024           // in this copy: known operands, 48 in the original
#define NSX (2*NU+4*NG)   // steps: 0..NU-1 an operation outside | NU..2NU-1 an operation inside | then (cat|il)(unknown on the left|right)(operand)
#define FAR 20000u      // a remainder whose rarest place still fits this many programs says too little
#define HITS 1024      // shortest agreeing programs tried for one remainder
typedef int32_t I;
#define INSUB
#include "mach.c"
static uint8_t*ar=0; static size_t na=0,ca=0; static uint32_t*of=0; static uint8_t*ln=0; static I nv=0,cv=0; static I*ht=0; static uint32_t hm=0;
static uint64_t hb(const uint8_t*b,int l){ uint64_t h=1469598103934665603ull^l; for(int i=0;i<l;i++){ h^=b[i]+1; h*=1099511628211ull; } return h^(h>>29); }
static void grow(){ uint32_t m=hm?hm*2+1:(1u<<20)-1; free(ht); ht=malloc(4ull*(m+1)); memset(ht,255,4ull*(m+1)); hm=m; for(I i=0;i<nv;i++){ uint32_t p=hb(ar+of[i],ln[i])&hm; while(ht[p]>=0) p=(p+1)&hm; ht[p]=i; } }
I intern(const uint8_t*b,int l){ if(!ht||(uint32_t)nv*2>hm) grow(); uint32_t p=hb(b,l)&hm; while(ht[p]>=0){ I k=ht[p]; if(ln[k]==l&&!memcmp(ar+of[k],b,l)) return k; p=(p+1)&hm; }
  if(nv==cv){ cv=cv?cv*2:1<<18; of=realloc(of,4ull*cv); ln=realloc(ln,cv); } if(na+l>ca){ ca=ca?ca*2:1<<22; ar=realloc(ar,ca); } memcpy(ar+na,b,l); of[nv]=na; ln[nv]=l; na+=l; ht[p]=nv; return nv++; }
int getv(I k,uint8_t*b){ memcpy(b,ar+of[k],ln[k]); return ln[k]; }
I nvals(){ return nv; }
// a rule: what every element can say of itself (symbol, parity from the front, parity from the back), yes/no relations to the others, how many copies stay, who comes first, what is written instead
typedef struct{ int32_t nb1,nb2; int32_t side[8]; uint8_t rel1[8][256]; uint8_t rel2[4][65536]; uint8_t cnt[4096]; uint8_t cls[4096]; uint8_t ord[65536]; uint8_t map[4]; } Rule;
static Rule*RU[NR]; static Mach MU[NR]; static uint8_t isM[NR]; static int nru=0; int machsize2(){ return sizeof(Mach); } static uint8_t ban[NU];
int rulesize(){ return sizeof(Rule); }
int ruleraw(const Rule*q,const uint8_t*x,int n,uint8_t*out,int cap){ int c[2048],b[2048],k[2048]; if(n>2000) return -1; for(int i=0;i<n;i++) b[i]=x[i]*4+(i&1)*2+((n-1-i)&1);
  for(int i=0;i<n;i++) c[i]=b[i]; for(int t=0;t<q->nb1;t++) for(int i=0;i<n;i++){ int y=0; if(q->side[t]==0){ for(int j=0;j<i&&!y;j++) y=q->rel1[t][b[i]*16+b[j]]; } else for(int j=i+1;j<n&&!y;j++) y=q->rel1[t][b[i]*16+b[j]]; c[i]|=y<<(4+t); }
  if(q->nb2){ int d[2048]; memcpy(d,c,4*n); for(int t=0;t<q->nb2;t++){ int u=q->nb1+t; for(int i=0;i<n;i++){ int y=0; if(q->side[u]==0){ for(int j=0;j<i&&!y;j++) y=q->rel2[t][d[i]*256+d[j]]; } else for(int j=i+1;j<n&&!y;j++) y=q->rel2[t][d[i]*256+d[j]]; c[i]|=y<<(4+u); } } }
  int tot=0; for(int i=0;i<n;i++){ k[i]=q->cnt[c[i]]; tot+=k[i]; } if(tot>cap) return -1; memset(out,255,tot); for(int i=0;i<n;i++) if(k[i]){ int p=0,a=q->cls[c[i]]; for(int j=0;j<n;j++) if(j!=i&&k[j]){ int z=q->cls[c[j]]; int before=j<i?q->ord[z*256+a]:!q->ord[a*256+z]; if(before) p+=k[j]; } for(int t=0;t<k[i];t++){ if(p+t>=tot||out[p+t]!=255) return -1; out[p+t]=q->map[x[i]]; } } return tot; }      // two in one place: no order at all
static int wordrun(int,const uint8_t*,int,uint8_t*);
static int raw(int o,const uint8_t*a,int l,uint8_t*r){ int n=0; if(o>=13&&isM[o-13]==3) return -1; if(o>=13&&isM[o-13]==2) return wordrun(o-13,a,l,r); if(o>=13) return isM[o-13]?machrun(MU+o-13,a,l,r,ML):ruleraw(RU[o-13],a,l,r,ML); switch(o){
  case 0: for(int i=0;i<l;i++) r[i]=a[l-1-i]; return l;
  case 1: for(int s=0;s<4;s++) for(int i=0;i<l;i++) if(a[i]==s) r[n++]=s; return n;
  case 2: if(!l) return 0; memcpy(r,a+1,l-1); return l-1;
  case 3: if(!l) return 0; memcpy(r,a,l-1); return l-1;
  case 4: for(int i=0;i<l;i+=2) r[n++]=a[i]; return n;
  case 5: for(int i=1;i<l;i+=2) r[n++]=a[i]; return n;
  case 6: if(!l) return 0; memcpy(r,a+1,l-1); r[l-1]=a[0]; return l;
  case 7: if(!l) return 0; memcpy(r+1,a,l-1); r[0]=a[l-1]; return l;
  case 8: if(2*l>ML) return -1; for(int i=0;i<l;i++) r[2*i]=r[2*i+1]=a[i]; return 2*l;
  case 9: { int s=0; for(int i=0;i<l;i++) if(!(s>>a[i]&1)){ s|=1<<a[i]; r[n++]=a[i]; } return n; }
  case 10: if(l) r[0]=a[0]; return l>0;
  case 11: if(l) r[0]=a[l-1]; return l>0;
  case 12: for(int i=0;i<l;i++) r[i]=(a[i]+1)&3; return l; } return -1; }
// how many of n examples does it answer exactly
int fits(const Rule*q,const uint8_t*x,const int*xs,const uint8_t*y,const int*ys,int n,int stop){ uint8_t o[600]; int ok=0; for(int i=0;i<n;i++){ int l=ruleraw(q,x+xs[i],xs[i+1]-xs[i],o,500); if(l==ys[i+1]-ys[i]&&!memcmp(o,y+ys[i],l)) ok++; else if(stop) return ok; } return ok; }
static int law_s[4096],law_n[4096],nl=0; static I*code=0; static int nc=0,cc=0;        // programs in postfix: -1 input, 0..12 unary, 100 cat, 101 il, 200+k kept law k
static I*memo[NU+4096]; static I mcap[NU+4096];
static I evalc(const I*c,int n,I x);
#define MEMO (1<<21)
static I u1(int o,I a){ if(a<0) return -1; if(a>=MEMO){ if(o>=NU) return evalc(code+law_s[o-NU],law_n[o-NU],a); uint8_t t[ML*2]; int l=raw(o,ar+of[a],ln[a],t); return l<0||l>ML?-1:intern(t,l); } if(a>=mcap[o]){ I c=mcap[o]?mcap[o]:1<<16; while(c<=a) c*=2; memo[o]=realloc(memo[o],4ull*c); for(I i=mcap[o];i<c;i++) memo[o][i]=-9; mcap[o]=c; } I r=memo[o][a]; if(r!=-9) return r;
  if(o<NU){ uint8_t t[ML*2]; int l=raw(o,ar+of[a],ln[a],t); r=l<0||l>ML?-1:intern(t,l); } else r=evalc(code+law_s[o-NU],law_n[o-NU],a); memo[o][a]=r; return r; }
static I b2(int o,I a,I b){ if(a<0||b<0) return -1; int la=ln[a],lb=ln[b]; if(la+lb>ML) return -1; uint8_t t[ML]; const uint8_t*p=ar+of[a],*q=ar+of[b]; if(o==0){ memcpy(t,p,la); memcpy(t+la,q,lb); } else { int n=0; for(int i=0;i<la||i<lb;i++){ if(i<la) t[n++]=p[i]; if(i<lb) t[n++]=q[i]; } } return intern(t,la+lb); }
static I evalc(const I*c,int n,I x){ I st[64]; int s=0; for(int i=0;i<n;i++){ I o=c[i]; if(o==-1) st[s++]=x; else if(o==100||o==101){ s--; st[s-1]=b2(o-100,st[s-1],st[s]); } else st[s-1]=u1(o>=200?NU+o-200:o,st[s-1]); if(st[s-1]<0) return -1; } return st[0]; }
int addprog(const I*c,int n){ if(nc+n>cc){ cc=(nc+n)*2+1024; code=realloc(code,4ull*cc); } memcpy(code+nc,c,4*n); nc+=n; return nc-n; }
int addlaw(const I*c,int n){ law_s[nl]=addprog(c,n); law_n[nl]=n; mcap[NU+nl]=0; memo[NU+nl]=0; return nl++; }
void clearlaws(){ for(int k=0;k<nl;k++){ free(memo[NU+k]); memo[NU+k]=0; mcap[NU+k]=0; } nl=0; nc=0; }
void evalmany(const I*c,int n,const I*x,int m,I*out){ for(int i=0;i<m;i++) out[i]=evalc(c,n,x[i]); }
// ---- inverses, tabulated from the operations themselves
static I*ps[NU],*pl[NU]; static I pn[NU]; static int lim[NU],sq[NU];     // sq: shortens by more than one, so values at the table's edge may have longer sources
static void invert(int o){ free(ps[o]); free(pl[o]); I*y=malloc(4*DOM); int d=99; for(I v=0;v<DOM;v++){ y[v]=u1(o,v); if(y[v]<0) continue; int e=(int)ln[y[v]]-(int)ln[v]; if(e<d) d=e; } lim[o]=7+d>3?7+d:3; sq[o]=d<-1; pn[o]=nv; ps[o]=calloc(nv+2,4); for(I v=0;v<DOM;v++) if(y[v]>=0) ps[o][y[v]+2]++; for(I i=0;i<=nv;i++) ps[o][i+1]+=ps[o][i]; pl[o]=malloc(4*DOM); for(I v=0;v<DOM;v++) if(y[v]>=0) pl[o][ps[o][y[v]+1]++]=v; free(y); }
void clearrules(){ for(int k=0;k<nru;k++){ free(memo[13+k]); memo[13+k]=0; mcap[13+k]=0; } nru=0; }
int addrule(const Rule*q){ if(!RU[nru]) RU[nru]=malloc(sizeof(Rule)); memcpy(RU[nru],q,sizeof(Rule)); isM[nru]=0; mcap[13+nru]=0; memo[13+nru]=0; nru++; invert(13+nru-1); return nru-1; }
int addmach(const Mach*q){ MU[nru]=*q; isM[nru]=1; mcap[13+nru]=0; memo[13+nru]=0; nru++; invert(13+nru-1); return nru-1; }
static I wcode[NR][400]; static int wlen_[NR]; static int wordrun(int k,const uint8_t*a,int l,uint8_t*r){ I v=evalc(wcode[k],wlen_[k],intern(a,l)); if(v<0) return -1; memcpy(r,ar+of[v],ln[v]); return ln[v]; }
int addword(const I*c,int n){ if(n>400) return -1; memcpy(wcode[nru],c,4*n); wlen_[nru]=n; isM[nru]=2; mcap[13+nru]=0; memo[13+nru]=0; nru++; invert(13+nru-1); return nru-1; }
/* a thing whose inside is not known: only the answers seen so far */
int addtable(const I*u,const I*v,int n){ int o=13+nru; isM[nru]=3; mcap[o]=DOM; memo[o]=realloc(memo[o],4ull*DOM); for(I i=0;i<DOM;i++) memo[o][i]=-1; for(int i=0;i<n;i++) if(u[i]<DOM) memo[o][u[i]]=v[i]; nru++; invert(o); return nru-1; }
void setban(const uint8_t*b){ memcpy(ban,b,13); } void setdead(const uint8_t*b){ memcpy(ban+13,b,NR); }
void init(){ uint8_t t[8]; intern(t,0); I a=0,b=1; for(int l=1;l<=7;l++){ for(I i=a;i<b;i++) for(int s=0;s<4;s++){ memcpy(t,ar+of[i],l-1); t[l-1]=s; intern(t,l); } a=b; b=nv; }
  for(int o=0;o<13;o++) invert(o); }
// what is left of y when the operand g is taken out of cat or il; -1 if y was not made with it. Worked out directly; the test compares it with running the operation forwards
static I rest(int o,int side,I y,I g){ int ly=ln[y],lg=ln[g],m=ly-lg; if(m<0) return -1; const uint8_t*p=ar+of[y],*q=ar+of[g]; if(o==0){ if(side==0){ if(memcmp(p+m,q,lg)) return -1; uint8_t t[ML]; memcpy(t,p,m); return intern(t,m); } if(memcmp(p,q,lg)) return -1; uint8_t t[ML]; memcpy(t,p+lg,m); return intern(t,m); }
  uint8_t t[ML]; int n=0; for(int i=0;i<m||i<lg;i++) for(int z=0;z<2;z++){ if(z==side){ if(i<m) t[i]=p[n++]; } else if(i<lg&&p[n++]!=q[i]) return -1; } return intern(t,m); }
I restof(int o,int side,I y,I g){ return rest(o,side,y,g); }
// ---- the simple known operands: the place itself, or one operation of it
static I gplace[NG][W],pid[W]; static int opr[NG],nop=0; static int pix[DOM]; static int ready=0; static void prep(){ for(int i=0;i<DOM;i++) pix[i]=-1; for(int u=0;u<W;u++){ pix[pid[u]]=u; } ready=1; }
void setplaces(const I*x){ memcpy(pid,x,4*W); prep(); }
// ---- states
typedef struct{ uint16_t c[W]; int n; I*v; uint64_t h; } Bo;                        // what is known
typedef struct{ uint64_t h; Bo*b; int par; int16_t step,dep; int root; } St; static St*S=0; static int ns=0,cs=0;       // a state keeps only its step; what is known is worked out again when it is taken up
static void thin(int i){ if(S[i].b){ free(S[i].b->v); free(S[i].b); S[i].b=0; } }
void reset(){ for(int i=0;i<ns;i++) thin(i); ns=0; if(!ready) prep(); }
static int push(Bo*b,int par,int step,int root,int dep){ if(ns==cs){ cs=cs?cs*2:4096; S=realloc(S,sizeof(St)*cs); } S[ns]=(St){b->h,b,par,step,dep,root}; return ns++; }
int root(const I*row,int id){ Bo*s=calloc(1,sizeof(Bo)); s->v=malloc(4*W); uint64_t h=7; for(int u=0;u<W;u++) if(row[u]>=0){ s->c[u]=1; s->v[s->n++]=row[u]; h=(h^(row[u]*100003ull+u))*1099511628211ull; } s->h=h; return push(s,-1,-1,id,0); }
static int cmp(const void*a,const void*b){ I x=*(I*)a,y=*(I*)b; return (x>y)-(x<y); }
// one step off. 0..12 outer unary; 13..68 outer binary (cat|il, unknown on the left|right, operand); 69..81 inner unary. returns state, -1 impossible, -2 too little left
static int off(const Bo*s,int step,int minp,Bo**out){ int un=step<NU?step:-1,in=step>=NU&&step<2*NU?step-NU:-1; Bo n; memset(&n,0,sizeof n); static I buf[W*SETCAP]; int bnn=0,known=0; uint64_t h=7; int o0[W]; int a=0; for(int u=0;u<W;u++){ o0[u]=a; a+=s->c[u]; }
  if(in<0){ for(int u=0;u<W;u++){ int c=s->c[u]; if(!c) continue; const I*v=s->v+o0[u]; I*t=buf+bnn; int k=0,many=0,mx=0,L=0;
      if(un>=0){ L=lim[step]; for(int j=0;j<c&&!many;j++){ I y=v[j]; if(ln[y]>mx) mx=ln[y]; if(y>=pn[step]) continue; I b=y?ps[step][y]:0,e=ps[step][y+1]; if(e-b>16||k+e-b>SETCAP||(sq[step]&&e>b&&ln[pl[step][e-1]]==7)){ many=1; break; } for(I i=b;i<e;i++) t[k++]=pl[step][i]; } }
      else { int z=step-2*NU,o=z/(2*NG),sd=z/NG%2,g=z%NG; I gv=gplace[g][u]; if(gv<0) continue; for(int j=0;j<c;j++){ I w=rest(o,sd,v[j],gv); if(w>=0) t[k++]=w; } if(!k) return -1; }
      if(many) continue; if(!k){ if(mx<=L) return -1; continue; } if(k>1){ qsort(t,k,4,cmp); int m=1; for(int i=1;i<k;i++) if(t[i]!=t[m-1]) t[m++]=t[i]; k=m; } n.c[u]=k; bnn+=k; known++; } }
  else { int o=in; static I sets[W][SETCAP]; int cn[W]; memset(cn,0,sizeof cn); for(int u=0;u<W;u++){ int c=s->c[u]; if(!c) continue; I t=u1(o,pid[u]); if(t<0||t>=DOM||pix[t]<0) continue; t=pix[t]; const I*v=s->v+o0[u]; if(!cn[t]){ memcpy(sets[t],v,4*c); cn[t]=c; } else { int m=0,i=0,j=0; while(i<cn[t]&&j<c){ if(sets[t][i]<v[j]) i++; else if(sets[t][i]>v[j]) j++; else { sets[t][m++]=v[j]; i++; j++; } } if(!m) return -1; cn[t]=m; } }
    for(int u=0;u<W;u++) if(cn[u]){ memcpy(buf+bnn,sets[u],4*cn[u]); bnn+=cn[u]; n.c[u]=cn[u]; known++; } }
  if(known<minp) return -2; int i=0; I first=-1; int diff=0; for(int u=0;u<W;u++) for(int j=0;j<n.c[u];j++,i++){ h=(h^(buf[i]*100003ull+u))*1099511628211ull; if(first<0) first=buf[i]; else if(buf[i]!=first) diff=1; } if(!diff) return -2;
  n.n=bnn; n.v=malloc(4*bnn); memcpy(n.v,buf,4*bnn); n.h=h; *out=malloc(sizeof n); **out=n; return 0; }
void slim(int i);
static Bo*thick(int i,int minp){ if(!S[i].b){ Bo*p=thick(S[i].par,minp); Bo*b=0; off(p,S[i].step,minp,&b); S[i].b=b; if(S[S[i].par].dep>0) thin(S[i].par); } return S[i].b; }
int peel(int si,int step,int minp){ Bo*n=0; int r=off(thick(si,minp),step,minp,&n); return r<0?r:push(n,si,step,S[si].root,S[si].dep+1); }
void slim(int i){ if(S[i].dep>0) thin(i); }
void drop(int si){ if(si==ns-1){ thin(si); ns--; } }
uint64_t hash(int si){ return S[si].h; } int depth(int si){ return S[si].dep; } int rootof(int si){ return S[si].root; }
int steps(int si,int*out){ int d=S[si].dep; for(int i=d-1;i>=0;i--){ out[i]=S[si].step; si=S[si].par; } return d; }
int known(int si,int*single){ Bo*b=thick(si,8); int k=0; *single=0; for(int u=0;u<SHORT;u++){ k+=b->c[u]>0; *single+=b->c[u]==1; } return k; }
int entries(int si,int cap,uint8_t*pl_,I*v,float*w,int lim_){ Bo*b=thick(si,8); int n=0,a=0; for(int u=0;u<lim_;u++){ int c=b->c[u]; for(int j=0;j<c&&j<cap;j++){ pl_[n]=u; v[n]=b->v[a+j]; w[n++]=1.f/(c<cap?c:cap); } a+=c; } return n; }
// forget every value above n (between rounds): nothing kept refers to them
static void cut(I n){ if(n>=nv) return; for(int o=0;o<NU+nl;o++){ if(mcap[o]>n){ for(I i=n;i<mcap[o];i++) memo[o][i]=-9; } for(I i=0;i<mcap[o]&&i<n;i++) if(memo[o][i]>=n) memo[o][i]=-9; } na=of[n]; nv=n; memset(ht,255,4ull*(hm+1)); for(I i=0;i<nv;i++){ uint32_t p=hb(ar+of[i],ln[i])&hm; while(ht[p]>=0) p=(p+1)&hm; ht[p]=i; } }
void rewindv(I n){ reset(); cut(n); }
void trimv(I n){ for(int i=0;i<ns;i++) slim(i); cut(n); }      // the same in the middle of a round: states work their values out again
// ---- the shelf: programs written shortest first, one for each behaviour on the 85 places
static I*R=0; static int nr=0,cr=0; static I*rp=0; static uint8_t*rc=0; static uint64_t*pk=0; static uint32_t*pst=0; static I*prow=0; static uint32_t pm=0;
static uint32_t*rh=0; static uint32_t rm=0;
static int att=0,ATT=400000;                                                           // a shelf stops growing after this many tries, new or not
static int addrow(const I*r,int o,int a,int b,int c){ att++; int d=0; I f=-1; int df=0; for(int u=0;u<W;u++){ if(r[u]>=0){ d++; if(f<0) f=r[u]; else if(r[u]!=f) df=1; } } if(d<60||!df) return -1; uint64_t h=5; for(int u=0;u<W;u++) h=(h^(uint32_t)r[u])*1099511628211ull; uint32_t p=(h^(h>>31))&rm; while(rh[p]){ if(!memcmp(R+(size_t)(rh[p]-1)*W,r,4*W)) return -1; p=(p+1)&rm; } memcpy(R+(size_t)nr*W,r,4*W); rp[3*nr]=o; rp[3*nr+1]=a; rp[3*nr+2]=b; rc[nr]=c; rh[p]=++nr; return nr-1; }
int shelf(int M,int maxc){ if(!ready) prep(); if(M>cr){ cr=M; R=realloc(R,4ull*W*M); rp=realloc(rp,12ull*M); rc=realloc(rc,M); prow=realloc(prow,4ull*W*M); } rm=1; while(rm<2u*M) rm=rm*2+1; free(rh); rh=calloc(rm+1ull,4); nr=0; att=0; I r[W]; for(int u=0;u<W;u++) r[u]=pid[u]; addrow(r,-1,-1,-1,0); int st[64]; st[0]=0; st[1]=1;
  for(int c=1;c<=maxc&&nr<M;c++){ for(int k=nl-1;k>=-NU;k--){ int o=k>=0?NU+k:k+NU; if(k<0&&(o>=13+nru||ban[o])) continue; for(int i=st[c-1];i<st[c]&&nr<M&&att<ATT;i++){ const I*a=R+(size_t)i*W; for(int u=0;u<W;u++) r[u]=u1(o,a[u]); addrow(r,k>=0?200+k:o,i,-1,c); } }
    for(int d=0;d<c&&nr<M&&att<ATT;d++) for(int i=st[d];i<st[d+1]&&nr<M;i++) for(int j=st[c-1-d];j<st[c-d]&&nr<M&&att<ATT;j++) for(int o=0;o<2&&nr<M;o++){ const I*a=R+(size_t)i*W,*b=R+(size_t)j*W; for(int u=0;u<W;u++) r[u]=b2(o,a[u],b[u]); addrow(r,100+o,i,j,c); }
    st[c+1]=nr; if(st[c+1]==st[c]||att>=ATT) break; }
  // postings: (place,value) -> rows
  uint32_t m=1; while(m<6u*(uint32_t)nr+1024) m=m*2+1; static uint32_t*cnt=0; for(;;){ pm=m; free(pk); free(pst); free(cnt); pk=calloc(m+1ull,8); cnt=calloc(m+1ull,4); pst=0; uint32_t used=0; int ok=1; for(int i=0;i<nr&&ok;i++) for(int u=0;u<W;u++){ I v=R[(size_t)i*W+u]; if(v<0) continue; uint64_t k=(uint64_t)v*W+u+1; uint32_t p=(k*11400714819323198485ull>>32)&m; while(pk[p]&&pk[p]!=k) p=(p+1)&m; if(!pk[p]){ pk[p]=k; if(++used>m/4*3){ ok=0; break; } } cnt[p]++; } if(ok) break; m=m*2+1; }
  pst=malloc(4ull*(pm+2)); uint32_t a=0; for(uint32_t p=0;p<=pm;p++){ pst[p]=a; a+=cnt[p]; } pst[pm+1]=a; memset(cnt,0,4ull*(pm+1)); for(int i=0;i<nr;i++) for(int u=0;u<W;u++){ I v=R[(size_t)i*W+u]; if(v<0) continue; uint64_t k=(uint64_t)v*W+u+1; uint32_t p=(k*11400714819323198485ull>>32)&pm; while(pk[p]!=k) p=(p+1)&pm; prow[pst[p]+cnt[p]++]=i; }
  return nr; }
int shelfcost(int r){ return rc[r]; } void shelfprog(int r,I*o){ memcpy(o,rp+3*r,12); } void shelfrow(int r,I*o){ memcpy(o,R+(size_t)r*W,4*W); }
static int post(int u,I v,uint32_t*b,uint32_t*e){ uint64_t k=(uint64_t)v*W+u+1; uint32_t p=(k*11400714819323198485ull>>32)&pm; while(pk[p]&&pk[p]!=k) p=(p+1)&pm; if(!pk[p]){ *b=*e=0; return 0; } *b=pst[p]; *e=pst[p+1]; return *e-*b; }
static I evrow(int r,I x){ I o=rp[3*r]; if(o==-1) return x; if(o>=100&&o<200){ I a=evrow(rp[3*r+1],x); if(a<0) return -1; return b2(o-100,a,evrow(rp[3*r+2],x)); } return u1(o>=200?NU+o-200:o,evrow(rp[3*r+1],x)); }
static int meet(const uint16_t*c,const I*v,int minp,int*out,int cap){ int o0[W],a=0,k=0,pl_[W]; uint32_t w[W]; for(int u=0;u<W;u++){ o0[u]=a; a+=c[u]; if(!c[u]) continue; uint32_t t=0,b,e; if(c[u]>8) t=1u<<30; else { for(int j=0;j<c[u];j++) t+=post(u,v[o0[u]+j],&b,&e); if(!t) return 0; } int j=k++; while(j>0&&w[j-1]>t){ w[j]=w[j-1]; pl_[j]=pl_[j-1]; j--; } w[j]=t; pl_[j]=u; }
  if(!k||w[0]>FAR) return 0; int bu=pl_[0],n=0;                                  // rarest places first
  for(int j=0;j<c[bu];j++){ uint32_t b,e; post(bu,v[o0[bu]+j],&b,&e); for(uint32_t q=b;q<e;q++){ if(q+12<e) __builtin_prefetch(R+(size_t)prow[q+12]*W+pl_[k>1]); const I*r=R+(size_t)prow[q]*W; int s=1,ok=1; for(int z=1;z<k&&ok;z++){ int u=pl_[z]; if(r[u]<0) continue; const I*x=v+o0[u]; if(c[u]==1) ok=*x==r[u]; else { ok=0; for(int i=0;i<c[u];i++) if(x[i]==r[u]){ ok=1; break; } } s++; } if(ok&&s>=minp){ out[n++]=prow[q]; if(n==cap) return n; } } }
  return n; }
int operands(const int*r,int n){ nop=n<NG?n:NG; for(int g=0;g<nop;g++){ opr[g]=r[g]; memcpy(gplace[g],R+(size_t)r[g]*W,4*W); } return nop; }
// ---- problems: their own answers, and the outsides a middle was seen through
static I*px[64],*py[64]; static int pq[64]; void problem(int i,const I*x,const I*y,int n){ px[i]=realloc(px[i],4*n+4); py[i]=realloc(py[i],4*n+4); memcpy(px[i],x,4*n); memcpy(py[i],y,4*n); pq[i]=n; }
typedef struct{ int prob; int gs,gn; int np; int op[3],sd[3],hs[3],hn[3]; } Cx; static Cx*X=0; static int nx=0,cx=0; void clearctx(){ nx=0; }
int ctx(int prob,int gs,int gn,int np,const int*op,const int*sd,const int*hs,const int*hn){ if(nx==cx){ cx=cx?cx*2:4096; X=realloc(X,sizeof(Cx)*cx); } Cx*c=X+nx; c->prob=prob; c->gs=gs; c->gn=gn; c->np=np; for(int i=0;i<np;i++){ c->op[i]=op[i]; c->sd[i]=sd[i]; c->hs[i]=hs[i]; c->hn[i]=hn[i]; } return nx++; }
// the shortest program on the shelf that agrees with a full row at every place it knows; -1 if none
int onshelf(const I*row,int*out,int cap){ uint16_t c[W]; I v[W]; int m=0; for(int u=0;u<W;u++){ c[u]=row[u]>=0; if(c[u]) v[m++]=row[u]; } return meet(c,v,60,out,cap); }
static int64_t nver=0,nstep=0; int64_t verified(){ return nver; }
static I whole(const Cx*c,const int*st,int d,int r,I x){ I u=evalc(code+c->gs,c->gn,x); if(u<0) return -1; I gv[16]; for(int i=0;i<d;i++){ if(st[i]>=2*NU){ gv[i]=evrow(opr[(st[i]-2*NU)%NG],u); if(gv[i]<0) return -1; } else if(st[i]>=NU){ u=u1(st[i]-NU,u); if(u<0) return -1; } }
  I m=evrow(r,u); for(int i=d-1;i>=0&&m>=0;i--){ if(st[i]<NU) m=u1(st[i],m); else if(st[i]>=2*NU){ int z=st[i]-2*NU,o=z/(2*NG); m=z/NG%2==0?b2(o,m,gv[i]):b2(o,gv[i],m); } } return m; }
int holds(int c,const int*st,int d,int r){ nver++; const Cx*k=X+c; int p=k->prob; for(int i=0;i<pq[p];i++) if(whole(k,st,d,r,px[p][i])!=py[p][i]) return 0; return 1; }
// all steps of one state: child[NS] = state or <0; meets the shelf at once. found: up to cap (child state, context, shelf row)
int expand(int si,int minp,const int*cxs,int ncx,const uint8_t*open_,int*child,int*found,int cap){ int k=0; static int hit[4096]; for(int s=0;s<NSX;s++){ child[s]=-1; int o=s<NU?s:s<2*NU?s-NU:-1; if(o>=13+nru||(o>=0&&ban[o])||(s>=2*NU&&(s-2*NU)%NG>=nop)) continue; nstep++; int c=peel(si,s,minp); if(c>=0&&S[c].h==S[si].h){ drop(c); c=-2; } child[s]=c; if(c<0) continue; int st[16]; int d=steps(c,st); int h=meet(S[c].b->c,S[c].b->v,minp,hit,HITS); thin(c); for(int i=0;i<ncx&&k<cap;i++){ if(!open_[X[cxs[i]].prob]) continue; for(int j=0;j<h;j++) if(holds(cxs[i],st,d,hit[j])){ found[3*k]=c; found[3*k+1]=cxs[i]; found[3*k+2]=hit[j]; k++; break; } } } slim(si); return k; }
int meetroot(int si,int minp,const int*cxs,int ncx,const uint8_t*open_,int*found,int cap){ static int hit[4096]; int k=0,h=meet(S[si].b->c,S[si].b->v,minp,hit,HITS); for(int i=0;i<ncx&&k<cap;i++){ if(!open_[X[cxs[i]].prob]) continue; for(int j=0;j<h;j++) if(holds(cxs[i],0,0,hit[j])){ found[3*k]=si; found[3*k+1]=cxs[i]; found[3*k+2]=hit[j]; k++; break; } } return k; }
int64_t nsteps(){ return nstep; }
#include "facts.c"
void factsid(int u,I v,float*f){ facts(ar+of[u],ln[u],ar+of[v],ln[v],f); }
// everything a policy may see of a state: average and largest facts (weight 1/size of the set, at most 4 of a set), and six exact counts
int seen(int si,uint8_t*pu,I*pv,float*w){ return entries(si,4,pu,pv,w,SHORT); }
void factsmany(const uint8_t*u,const I*v,int n,float*f){ for(int i=0;i<n;i++) factsid(u[i],v[i],f+(size_t)i*NF); }
// single values of a state, -1 where nothing or more than one thing is known
int single(int si,I*row){ Bo*b=thick(si,8); int a=0,k=0; for(int u=0;u<W;u++){ row[u]=b->c[u]==1?b->v[a]:-1; k+=b->c[u]==1; a+=b->c[u]; } return k; }
int nstepsx(){ return NSX; } int sizes(int*o){ o[0]=NU; o[1]=NG; o[2]=NR; return 0; }
// ---- small rules, all at once: one order, one yes/no fact that decides who stays, one or two copies, nothing rewritten
static I*A=0; static int nA=0,cA=0; static int*As=0;
// F: facts of every element of every place [element][nf]; off_[place]; perm: for every order the elements of every place in that order
int rulerows(const uint8_t*F,const int*off_,int nf,const uint8_t*perm,int no,const uint8_t*use){ int E=off_[W]; if(!A){ cA=1<<16; A=malloc(4ull*W*cA); As=malloc(16ull*cA); } nA=0; uint32_t m=(1<<18)-1; uint32_t*h=calloc(m+1,4); for(int o=0;o<no;o++) for(int f=-1;f<nf;f++){ if(f>=0&&!use[f]) continue; for(int pol=0;pol<(f<0?1:2);pol++) for(int n=1;n<=2;n++){ if(nA==cA) goto end; I*r=A+(size_t)nA*W; int ok=1,df=0; for(int u=0;u<W;u++){ int a=off_[u],l=off_[u+1]-a; const uint8_t*x=ar+of[pid[u]]; uint8_t t[ML]; int k=0; for(int i=0;i<l;i++){ int e=perm[o*E+a+i]; if(f<0||F[(a+e)*nf+f]==pol) for(int c=0;c<n;c++) t[k++]=x[e]; } r[u]=intern(t,k); df|=r[u]!=r[0]; } if(!df||!ok) continue; uint64_t z=5; for(int u=0;u<W;u++) z=(z^(uint32_t)r[u])*1099511628211ull; uint32_t p=(z^(z>>31))&m; int dup=0; while(h[p]){ if(!memcmp(A+(size_t)(h[p]-1)*W,r,4*W)){ dup=1; break; } p=(p+1)&m; } if(dup) continue; As[4*nA]=o; As[4*nA+1]=f; As[4*nA+2]=pol; As[4*nA+3]=n; h[p]=++nA; } } end: free(h); return nA; }
void rulespec(int i,int*o){ memcpy(o,As+4*i,16); } void rulerow(int i,I*o){ memcpy(o,A+(size_t)i*W,4*W); }
// the first small rule that says a row at every place it knows
int rulehit(const I*t){ int q[W],k=0; for(int u=W-1;u>=0;u--) if(t[u]>=0) q[k++]=u; for(int i=0;i<nA;i++){ const I*r=A+(size_t)i*W; int j=0; for(;j<k;j++) if(r[q[j]]!=t[q[j]]) break; if(j==k) return i; } return -1; }
// half explanations: a small rule that is one part of cat or il everywhere. out: rule, way (operation*2 + side of what is left), how much it says (per thousand); rows: what is left
int halves(const I*t,int*out,I*rows,int cap){ int q[W],k=0,tot=0,n=0; for(int u=W-1;u>=0;u--) if(t[u]>=0){ q[k++]=u; tot+=ln[t[u]]; } if(!tot) return 0; I b[W]; for(int i=0;i<nA&&n<cap;i++){ const I*r=A+(size_t)i*W; int s=0; for(int j=0;j<k;j++) s+=ln[r[q[j]]]; if(s*20<tot*3||s*20>tot*19) continue; for(int w=0;w<4&&n<cap;w++){ int j=0; for(;j<k;j++){ b[q[j]]=rest(w/2,w%2,t[q[j]],r[q[j]]); if(b[q[j]]<0) break; } if(j<k) continue; for(int u=0;u<W;u++) rows[(size_t)n*W+u]=t[u]>=0?b[u]:-1; out[3*n]=i; out[3*n+1]=w; out[3*n+2]=s*1000/tot; n++; } } return n; }
// factoring: which two small rules, one after the other, say this row at every place that can be followed? out: first, second
int split(const I*r,const I*pl,int*out,int cap){ int n=0; for(int f=0;f<nA&&n<cap;f++){ const I*a=A+(size_t)f*W; I need[W]; int q[W],k=0,id=1; for(int u=0;u<W;u++){ need[u]=-1; id&=a[u]==pl[u]; } if(id) continue; int bad=0,seen=0;
  for(int u=0;u<W&&!bad;u++){ if(r[u]<0||a[u]<0) continue; int v=-1; if(a[u]<85) v=a[u]; else for(int z=85;z<W;z++) if(pl[z]==a[u]){ v=z; break; } if(v<0) continue; seen++; if(need[v]<0) need[v]=r[u]; else if(need[v]!=r[u]) bad=1; } if(bad||seen<60) continue;
  for(int u=W-1;u>=0;u--) if(need[u]>=0) q[k++]=u; if(k<4) continue;
  for(int g=0;g<nA&&n<cap;g++){ const I*b=A+(size_t)g*W; int j=0; for(;j<k;j++) if(b[q[j]]!=need[q[j]]) break; if(j<k) continue; id=1; for(int u=0;u<W&&id;u++) id&=b[u]==pl[u]; if(!id){ out[2*n]=f; out[2*n+1]=g; n++; } } } return n; }
// ---- a middle nobody was shown. If something small (a small rule, or one of the np shortest programs) is done first, what must be done after it? That is a new table, over the middle lists.
static int needof(const I*a,const I*t,I*need){ for(int u=0;u<W;u++) need[u]=-1; int k=0; for(int u=0;u<W;u++){ if(t[u]<0||a[u]<0||a[u]>=DOM) continue; int v=pix[a[u]]; if(v<0) continue; if(need[v]<0){ need[v]=t[u]; k++; } else if(need[v]!=t[u]) return -1; } return k; }
int needrow(const I*a,const I*t,I*need){ return needof(a,t,need); }
// both ends unknown (small rule after small rule), or one end known (a program of the language, up to the whole shelf). out: first, second (rules 0..nA-1, programs nA+row)
int bridge(const I*t,int np,int minp,int*out,int cap){ int n=0; static int hit[4096]; if(np>nr) np=nr; for(int f=0;f<nA+np&&n<cap;f++){ const I*a=f<nA?A+(size_t)f*W:R+(size_t)(f-nA)*W; int id=1; for(int u=0;u<W&&id;u++) id&=a[u]==pid[u]; if(id) continue; I need[W]; int k=needof(a,t,need); if(k<minp) continue; int q[W],m=0; for(int u=W-1;u>=0;u--) if(need[u]>=0) q[m++]=u; int d=0; for(int j=1;j<m&&d<4;j++) d+=need[q[j]]!=need[q[j-1]]; if(d<4) continue;
    for(int g=0;g<nA&&n<cap;g++){ const I*b=A+(size_t)g*W; int j=0; for(;j<m;j++) if(b[q[j]]!=need[q[j]]) break; if(j==m){ out[2*n]=f; out[2*n+1]=g; n++; } }
    if(f<nA&&nr>1){ uint16_t c[W]; I v[W]; int z=0; for(int u=0;u<W;u++){ c[u]=need[u]>=0; if(c[u]) v[z++]=need[u]; } int h=meet(c,v,minp,hit,4); for(int j=0;j<h&&n<cap;j++) if(hit[j]>0){ out[2*n]=f; out[2*n+1]=nA+hit[j]; n++; } } } return n; }
// every middle table of a row whose 21 shortest places are all known: (rule, table)
int middles(const I*t,int*out,I*rows,int cap){ int n=0; for(int f=0;f<nA&&n<cap;f++){ I*r=rows+(size_t)n*W; if(needof(A+(size_t)f*W,t,r)<40) continue; int ok=1; for(int u=0;u<21&&ok;u++) ok=r[u]>=0; if(ok) out[n++]=f; } return n; }
int shelfn(){ return nr; }
// ---- something carried, seen only through a known operation that comes after it and loses part of it (o: an operation 0..NU-1; bt 0|1: or cat|il with the list itself on the left first)
static const I*iT; static int iP[W],iN,iO,iF,iB; static Mach iM; static uint8_t je[MK][MJ][4],jf[MK][4],jb[MJ][4]; static int vf,vb; static int64_t inod,imax; static Mach*iOut; static int inout,icap;
static int ifw(int e,int p,int h,int k,uint8_t*o,const uint8_t*hb2);
static int ibk(int e,int p,int h,uint8_t*hb2){ if(++inod>imax) return 2; I x=pid[iP[e]]; int n=ln[x]; uint8_t c[8]; memcpy(c,ar+of[x],n); for(;;){ hb2[p]=h; if(!p){ uint8_t o[24]; return ifw(e,0,0,0,o,hb2); } int a=c[p]; if(!jb[h][a]){ jb[h][a]=1; int r=0,u=vb; for(int t=0;t<=u&&t<iB&&!r;t++){ if(t==u) vb=u+1; iM.nb[h][a]=t; uint8_t h3[8]; memcpy(h3,hb2,8); r=ibk(e,p-1,t,h3); if(!r) vb=u; } if(!r) jb[h][a]=0; return r; } h=iM.nb[h][a]; p--; } }
static int ifw(int e,int p,int h,int k,uint8_t*o,const uint8_t*hb2){ if(++inod>imax) return 2; I x=pid[iP[e]]; int n=ln[x]; uint8_t c[8]; memcpy(c,ar+of[x],n);
  for(;;){ if(p==n){ I v=u1(iO,intern(o,k)); if(v!=iT[iP[e]]) return 0; e++; if(e==iN){ iM.kf=vf; iM.kb=vb; iM.each=0; iOut[inout++]=iM; return inout>=icap; } uint8_t h3[8]; return ibk(e,ln[pid[iP[e]]]-1,0,h3); }
    int a=c[p],b=hb2[p]; if(!je[h][b][a]){ je[h][b][a]=1; int r=0; for(int z=0;z<5&&!r;z++){ int s=z==0?a:z==1?-1:z-2+(z-2>=a); if(s<0) iM.el[h][b][a]=0; else { iM.el[h][b][a]=1; iM.es[h][b][a][0]=s; } uint8_t o2[24]; memcpy(o2,o,k); r=ifw(e,p,h,k,o2,hb2); } if(!r) je[h][b][a]=0; return r; }
    for(int q=0;q<iM.el[h][b][a];q++) o[k++]=iM.es[h][b][a][q]; if(p==n-1){ p++; continue; }
    if(!jf[h][a]){ jf[h][a]=1; int r=0,u=vf; for(int t=0;t<=u&&t<iF&&!r;t++){ if(t==u) vf=u+1; iM.nf[h][a]=t; uint8_t o2[24]; memcpy(o2,o,k); r=ifw(e,p+1,t,k,o2,hb2); if(!r) vf=u; } if(!r) jf[h][a]=0; return r; }
    h=iM.nf[h][a]; p++; } }
int inner(const I*row,int o,const int*shapes,int ns,int64_t budget,Mach*out,int cap){ iT=row; iO=o; iOut=out; icap=cap; iN=0; for(int u=1;u<W;u++) if(row[u]>=0&&ln[pid[u]]<=5&&ln[pid[u]]>0) iP[iN++]=u; if(iN<40) return 0;
  for(int i=0;i<ns;i++){ iF=shapes[2*i]; iB=shapes[2*i+1]; memset(je,0,sizeof je); memset(jf,0,sizeof jf); memset(jb,0,sizeof jb); memset(&iM,0,sizeof iM); memset(iM.nf,255,sizeof iM.nf); memset(iM.nb,255,sizeof iM.nb); memset(iM.el,3,sizeof iM.el); vf=vb=1; inod=0; imax=budget; inout=0; uint8_t h3[8]; ibk(0,ln[pid[iP[0]]]-1,0,h3); if(inout) return inout; } return 0; }
// what a rule's relations say of every element (its state), and the order in which it would write all of them
int rulestate(const Rule*q,const uint8_t*x,int n,int*c){ int b[256]; if(n>250) return -1; for(int i=0;i<n;i++) c[i]=b[i]=x[i]*4+(i&1)*2+((n-1-i)&1);
  for(int t=0;t<q->nb1;t++) for(int i=0;i<n;i++){ int y=0; if(q->side[t]==0){ for(int j=0;j<i&&!y;j++) y=q->rel1[t][b[i]*16+b[j]]; } else for(int j=i+1;j<n&&!y;j++) y=q->rel1[t][b[i]*16+b[j]]; c[i]|=y<<(4+t); }
  if(q->nb2){ int d[256]; memcpy(d,c,4*n); for(int t=0;t<q->nb2;t++){ int u=q->nb1+t; for(int i=0;i<n;i++){ int y=0; if(q->side[u]==0){ for(int j=0;j<i&&!y;j++) y=q->rel2[t][d[i]*256+d[j]]; } else for(int j=i+1;j<n&&!y;j++) y=q->rel2[t][d[i]*256+d[j]]; c[i]|=y<<(4+u); } } } return 0; }
int ruleorder(const Rule*q,const uint8_t*x,int n,int*perm){ int c[256]; if(rulestate(q,x,n,c)<0) return -1; for(int i=0;i<n;i++) perm[i]=-1; for(int i=0;i<n;i++){ int p=0,a=q->cls[c[i]]; for(int j=0;j<n;j++) if(j!=i){ int z=q->cls[c[j]]; p+=j<i?q->ord[z*256+a]:!q->ord[a*256+z]; } if(perm[p]>=0) return -1; perm[p]=i; } return 0; }
#include "look.c"
