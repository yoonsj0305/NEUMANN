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
#define NS 82
#define NR 16             // operations the system has made for itself: rules, in slots 13..28
#define NU (13+NR)
#define NSX (NS+2*NR)     // 82+2r: a made operation outside, 83+2r: inside
#define FAR 20000u      // a remainder whose rarest place still fits this many programs says too little
#define HITS 1024      // shortest agreeing programs tried for one remainder
typedef int32_t I;
static uint8_t*ar=0; static size_t na=0,ca=0; static uint32_t*of=0; static uint8_t*ln=0; static I nv=0,cv=0; static I*ht=0; static uint32_t hm=0;
static uint64_t hb(const uint8_t*b,int l){ uint64_t h=1469598103934665603ull^l; for(int i=0;i<l;i++){ h^=b[i]+1; h*=1099511628211ull; } return h^(h>>29); }
static void grow(){ uint32_t m=hm?hm*2+1:(1u<<20)-1; free(ht); ht=malloc(4ull*(m+1)); memset(ht,255,4ull*(m+1)); hm=m; for(I i=0;i<nv;i++){ uint32_t p=hb(ar+of[i],ln[i])&hm; while(ht[p]>=0) p=(p+1)&hm; ht[p]=i; } }
I intern(const uint8_t*b,int l){ if(!ht||(uint32_t)nv*2>hm) grow(); uint32_t p=hb(b,l)&hm; while(ht[p]>=0){ I k=ht[p]; if(ln[k]==l&&!memcmp(ar+of[k],b,l)) return k; p=(p+1)&hm; }
  if(nv==cv){ cv=cv?cv*2:1<<18; of=realloc(of,4ull*cv); ln=realloc(ln,cv); } if(na+l>ca){ ca=ca?ca*2:1<<22; ar=realloc(ar,ca); } memcpy(ar+na,b,l); of[nv]=na; ln[nv]=l; na+=l; ht[p]=nv; return nv++; }
int getv(I k,uint8_t*b){ memcpy(b,ar+of[k],ln[k]); return ln[k]; }
I nvals(){ return nv; }
// a rule: what every element can say of itself (symbol, parity from the front, parity from the back), yes/no relations to the others, how many copies stay, who comes first, what is written instead
typedef struct{ int32_t nb1,nb2; int32_t side[8]; uint8_t rel1[8][256]; uint8_t rel2[4][65536]; uint8_t cnt[4096]; uint8_t cls[4096]; uint8_t ord[65536]; uint8_t map[4]; } Rule;
static Rule*RU[NR]; static int nru=0; static uint8_t ban[NU];
int rulesize(){ return sizeof(Rule); }
int ruleraw(const Rule*q,const uint8_t*x,int n,uint8_t*out,int cap){ int c[2048],b[2048],k[2048]; if(n>2000) return -1; for(int i=0;i<n;i++) b[i]=x[i]*4+(i&1)*2+((n-1-i)&1);
  for(int i=0;i<n;i++) c[i]=b[i]; for(int t=0;t<q->nb1;t++) for(int i=0;i<n;i++){ int y=0; if(q->side[t]==0){ for(int j=0;j<i&&!y;j++) y=q->rel1[t][b[i]*16+b[j]]; } else for(int j=i+1;j<n&&!y;j++) y=q->rel1[t][b[i]*16+b[j]]; c[i]|=y<<(4+t); }
  if(q->nb2){ int d[2048]; memcpy(d,c,4*n); for(int t=0;t<q->nb2;t++){ int u=q->nb1+t; for(int i=0;i<n;i++){ int y=0; if(q->side[u]==0){ for(int j=0;j<i&&!y;j++) y=q->rel2[t][d[i]*256+d[j]]; } else for(int j=i+1;j<n&&!y;j++) y=q->rel2[t][d[i]*256+d[j]]; c[i]|=y<<(4+u); } } }
  int tot=0; for(int i=0;i<n;i++){ k[i]=q->cnt[c[i]]; tot+=k[i]; } if(tot>cap) return -1; memset(out,255,tot); for(int i=0;i<n;i++) if(k[i]){ int p=0,a=q->cls[c[i]]; for(int j=0;j<n;j++) if(j!=i&&k[j]){ int z=q->cls[c[j]]; int before=j<i?q->ord[z*256+a]:!q->ord[a*256+z]; if(before) p+=k[j]; } for(int t=0;t<k[i];t++){ if(p+t>=tot||out[p+t]!=255) return -1; out[p+t]=q->map[x[i]]; } } return tot; }      // two in one place: no order at all
static int raw(int o,const uint8_t*a,int l,uint8_t*r){ int n=0; if(o>=13) return ruleraw(RU[o-13],a,l,r,ML); switch(o){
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
int addrule(const Rule*q){ if(!RU[nru]) RU[nru]=malloc(sizeof(Rule)); memcpy(RU[nru],q,sizeof(Rule)); mcap[13+nru]=0; memo[13+nru]=0; nru++; invert(13+nru-1); return nru-1; }
void setban(const uint8_t*b){ memcpy(ban,b,13); }
void init(){ uint8_t t[8]; intern(t,0); I a=0,b=1; for(int l=1;l<=7;l++){ for(I i=a;i<b;i++) for(int s=0;s<4;s++){ memcpy(t,ar+of[i],l-1); t[l-1]=s; intern(t,l); } a=b; b=nv; }
  for(int o=0;o<13;o++) invert(o); }
typedef struct{ uint64_t k; I*y; uint16_t*w,*h; } BT; static BT*bt=0; static uint32_t bm=0,bn=0;
#define BW 5461
static BT*btab(int o,int side,I g){ if(!bt){ bm=(1<<16)-1; bt=calloc(bm+1,sizeof(BT)); } uint64_t k=((uint64_t)g*4+o*2+side)+1; uint32_t p=(k*11400714819323198485ull>>40)&bm; while(bt[p].k&&bt[p].k!=k) p=(p+1)&bm; BT*b=bt+p; if(b->k) return b; if(bn>=6000){ for(uint32_t q=0;q<=bm;q++) if(bt[q].k){ free(bt[q].y); free(bt[q].w); free(bt[q].h); bt[q].k=0; } bn=0; p=(k*11400714819323198485ull>>40)&bm; b=bt+p; } bn++; b->k=k; b->y=malloc(4*BW); b->w=malloc(2*BW); b->h=calloc(16384,2);   // chained by first position
  for(I v=0;v<BW;v++){ I y=side==0?b2(o,v,g):b2(o,g,v); b->y[v]=y; uint32_t q=((uint32_t)y*2654435761u)>>18; b->w[v]=b->h[q]; b->h[q]=v+1; } return b; }
// ---- the simple known operands: the place itself, or one operation of it
static I gplace[14][W],pid[W]; static int pix[DOM]; static int ready=0; static void prep(){ for(int i=0;i<DOM;i++) pix[i]=-1; for(int u=0;u<W;u++){ pix[pid[u]]=u; gplace[0][u]=pid[u]; for(int o=0;o<13;o++) gplace[1+o][u]=u1(o,pid[u]); } ready=1; }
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
static int off(const Bo*s,int step0,int minp,Bo**out){ int step=step0,un=step0<13?step0:-1,in=step0>=69&&step0<82?step0-69:-1; if(step0>=NS){ if((step0-NS)%2==0) un=13+(step0-NS)/2; else in=13+(step0-NS)/2; } if(un>=0) step=un;  Bo n; memset(&n,0,sizeof n); static I buf[W*SETCAP]; int bnn=0,known=0; uint64_t h=7; int o0[W]; int a=0; for(int u=0;u<W;u++){ o0[u]=a; a+=s->c[u]; }
  if(in<0){ for(int u=0;u<W;u++){ int c=s->c[u]; if(!c) continue; const I*v=s->v+o0[u]; I*t=buf+bnn; int k=0,many=0,mx=0,L; 
      if(un>=0){ L=lim[step]; for(int j=0;j<c&&!many;j++){ I y=v[j]; if(ln[y]>mx) mx=ln[y]; if(y>=pn[step]) continue; I b=y?ps[step][y]:0,e=ps[step][y+1]; if(e-b>16||k+e-b>SETCAP||(sq[step]&&e>b&&ln[pl[step][e-1]]==7)){ many=1; break; } for(I i=b;i<e;i++) t[k++]=pl[step][i]; } }
      else { int z=step-13,o=z/28,sd=z/14%2,g=z%14; I gv=gplace[g][u]; if(gv<0) continue; BT*b=btab(o,sd,gv); if(!b) continue; L=6; for(int j=0;j<c&&!many;j++){ I y=v[j]; if(ln[y]>mx) mx=ln[y]; for(int w=b->h[((uint32_t)y*2654435761u)>>18];w;w=b->w[w-1]) if(b->y[w-1]==y){ if(k>=SETCAP){ many=1; break; } t[k++]=w-1; } } }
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
static void cut(I n){ if(n>=nv) return; for(int o=0;o<NU+nl;o++){ if(mcap[o]>n){ for(I i=n;i<mcap[o];i++) memo[o][i]=-9; } for(I i=0;i<mcap[o]&&i<n;i++) if(memo[o][i]>=n) memo[o][i]=-9; } if(bt) for(uint32_t p=0;p<=bm;p++) if(bt[p].k){ free(bt[p].y); free(bt[p].w); free(bt[p].h); bt[p].k=0; } bn=0; na=of[n]; nv=n; memset(ht,255,4ull*(hm+1)); for(I i=0;i<nv;i++){ uint32_t p=hb(ar+of[i],ln[i])&hm; while(ht[p]>=0) p=(p+1)&hm; ht[p]=i; } }
void rewindv(I n){ reset(); cut(n); }
void trimv(I n){ for(int i=0;i<ns;i++) slim(i); cut(n); }      // the same in the middle of a round: states work their values out again
// ---- the shelf: programs written shortest first, one for each behaviour on the 85 places
static I*R=0; static int nr=0,cr=0; static I*rp=0; static uint8_t*rc=0; static uint64_t*pk=0; static uint32_t*pst=0; static I*prow=0; static uint32_t pm=0;
static uint32_t*rh=0; static uint32_t rm=0;
static int addrow(const I*r,int o,int a,int b,int c){ int d=0; I f=-1; int df=0; for(int u=0;u<W;u++){ if(r[u]>=0){ d++; if(f<0) f=r[u]; else if(r[u]!=f) df=1; } } if(d<60||!df) return -1; uint64_t h=5; for(int u=0;u<W;u++) h=(h^(uint32_t)r[u])*1099511628211ull; uint32_t p=(h^(h>>31))&rm; while(rh[p]){ if(!memcmp(R+(size_t)(rh[p]-1)*W,r,4*W)) return -1; p=(p+1)&rm; } memcpy(R+(size_t)nr*W,r,4*W); rp[3*nr]=o; rp[3*nr+1]=a; rp[3*nr+2]=b; rc[nr]=c; rh[p]=++nr; return nr-1; }
int shelf(int M,int maxc){ if(!ready) prep(); if(M>cr){ cr=M; R=realloc(R,4ull*W*M); rp=realloc(rp,12ull*M); rc=realloc(rc,M); prow=realloc(prow,4ull*W*M); } rm=1; while(rm<2u*M) rm=rm*2+1; free(rh); rh=calloc(rm+1ull,4); nr=0; I r[W]; for(int u=0;u<W;u++) r[u]=pid[u]; addrow(r,-1,-1,-1,0); int st[64]; st[0]=0; st[1]=1;
  for(int c=1;c<=maxc&&nr<M;c++){ for(int k=nl-1;k>=-NU;k--){ int o=k>=0?NU+k:k+NU; if(k<0&&(o>=13+nru||ban[o])) continue; for(int i=st[c-1];i<st[c]&&nr<M;i++){ const I*a=R+(size_t)i*W; for(int u=0;u<W;u++) r[u]=u1(o,a[u]); addrow(r,k>=0?200+k:o,i,-1,c); } }
    for(int d=0;d<c&&nr<M;d++) for(int i=st[d];i<st[d+1]&&nr<M;i++) for(int j=st[c-1-d];j<st[c-d]&&nr<M;j++) for(int o=0;o<2&&nr<M;o++){ const I*a=R+(size_t)i*W,*b=R+(size_t)j*W; for(int u=0;u<W;u++) r[u]=b2(o,a[u],b[u]); addrow(r,100+o,i,j,c); }
    st[c+1]=nr; if(st[c+1]==st[c]) break; }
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
// ---- problems: their own answers, and the outsides a middle was seen through
static I*px[64],*py[64]; static int pq[64]; void problem(int i,const I*x,const I*y,int n){ px[i]=realloc(px[i],4*n+4); py[i]=realloc(py[i],4*n+4); memcpy(px[i],x,4*n); memcpy(py[i],y,4*n); pq[i]=n; }
typedef struct{ int prob; int gs,gn; int np; int op[3],sd[3],hs[3],hn[3]; } Cx; static Cx*X=0; static int nx=0,cx=0; void clearctx(){ nx=0; }
int ctx(int prob,int gs,int gn,int np,const int*op,const int*sd,const int*hs,const int*hn){ if(nx==cx){ cx=cx?cx*2:4096; X=realloc(X,sizeof(Cx)*cx); } Cx*c=X+nx; c->prob=prob; c->gs=gs; c->gn=gn; c->np=np; for(int i=0;i<np;i++){ c->op[i]=op[i]; c->sd[i]=sd[i]; c->hs[i]=hs[i]; c->hn[i]=hn[i]; } return nx++; }
// the middle of one context from everything its problem was asked: pairs (place, value) of any length; -1 if the outside contradicts an answer or the middle is no function
int fullmid(int c,const I*x,const I*y,int n,I*out){ const Cx*k=X+c; int m=0; for(int e=0;e<n;e++){ if(y[e]<0) continue; I A[SETCAP],B[SETCAP]; int na_=1,ok=1; A[0]=y[e]; for(int i=0;i<k->np&&ok;i++){ int nb=0,mx=0,L; BT*b=0; if(k->hn[i]){ I g=evalc(code+k->hs[i],k->hn[i],x[e]); if(g<0){ ok=0; break; } b=btab(k->op[i]-100,k->sd[i],g); L=6; } else L=lim[k->op[i]];
      for(int j=0;j<na_&&ok;j++){ I v=A[j]; if(ln[v]>mx) mx=ln[v]; if(b){ for(int w=b->h[((uint32_t)v*2654435761u)>>18];w;w=b->w[w-1]) if(b->y[w-1]==v){ if(nb>=SETCAP){ ok=0; break; } B[nb++]=w-1; } } else { int o=k->op[i]; if(v>=pn[o]) continue; I p=v?ps[o][v]:0,q=ps[o][v+1]; if(q-p>16||nb+q-p>SETCAP||(sq[o]&&q>p&&ln[pl[o][q-1]]==7)){ ok=0; break; } for(I t=p;t<q;t++) B[nb++]=pl[o][t]; } }
      if(!ok) break; if(!nb){ if(mx<=L) return -1; ok=0; break; } qsort(B,nb,4,cmp); na_=0; for(int j=0;j<nb;j++) if(!j||B[j]!=B[j-1]) A[na_++]=B[j]; }
    if(!ok||na_!=1) continue; I u=evalc(code+k->gs,k->gn,x[e]); if(u<0) continue; int j=0; for(;j<m;j++) if(out[2*j]==u) break; if(j<m){ if(out[2*j+1]!=A[0]) return -1; } else { out[2*m]=u; out[2*m+1]=A[0]; m++; } } return m; }
// the same for all contexts at once, places in order; then: do two of them agree everywhere they meet?
static I*fm=0; static int*fs=0; static int cmp2(const void*a,const void*b){ I x=*(I*)a,y=*(I*)b; return (x>y)-(x<y); }
void fullall(const int*c,const int*prob,int n,const I*x,const I*const*y,int m,int8_t*alive,I*row){ free(fm); free(fs); fs=malloc(4*(n+1)); int cap_=1<<20,k=0; fm=malloc(4*cap_); I o[2*256]; for(int i=0;i<n;i++){ fs[i]=k; int z=fullmid(c[i],x,y[prob[i]],m,o); alive[i]=z>0; for(int u=0;u<W;u++) row[(size_t)i*W+u]=-1; if(z>0){ qsort(o,z,8,cmp2); if(k+2*z>cap_){ cap_*=2; fm=realloc(fm,4ull*cap_); } memcpy(fm+k,o,8*z); k+=2*z; for(int j=0;j<z;j++) if(o[2*j]<DOM&&pix[o[2*j]]>=0) row[(size_t)i*W+pix[o[2*j]]]=o[2*j+1]; } } fs[n]=k; }
int getfull(int i,I*o){ memcpy(o,fm+fs[i],4*(fs[i+1]-fs[i])); return (fs[i+1]-fs[i])/2; }
void compat(const int*p,int n,int*out){ for(int q=0;q<n;q++){ int a=fs[p[2*q]],ae=fs[p[2*q]+1],b=fs[p[2*q+1]],be=fs[p[2*q+1]+1],s=0; while(a<ae&&b<be){ if(fm[a]<fm[b]) a+=2; else if(fm[a]>fm[b]) b+=2; else { if(fm[a+1]!=fm[b+1]){ s=-1; break; } s++; a+=2; b+=2; } } out[q]=s; } }
// the shortest program on the shelf that agrees with a full row at every place it knows; -1 if none
int onshelf(const I*row,int*out,int cap){ uint16_t c[W]; I v[W]; int m=0; for(int u=0;u<W;u++){ c[u]=row[u]>=0; if(c[u]) v[m++]=row[u]; } return meet(c,v,60,out,cap); }
static int64_t nver=0,nstep=0; int64_t verified(){ return nver; }
static I whole(const Cx*c,const int*st,int d,int r,I x){ I u=evalc(code+c->gs,c->gn,x); if(u<0) return -1; I gv[16]; for(int i=0;i<d;i++){ if(st[i]>=69&&(st[i]<NS||(st[i]-NS)%2)) { u=u1(st[i]<NS?st[i]-69:13+(st[i]-NS)/2,u); if(u<0) return -1; } else if(st[i]>=13&&st[i]<69){ int g=(st[i]-13)%14; gv[i]=g?u1(g-1,u):u; if(gv[i]<0) return -1; } }
  I m=evrow(r,u); for(int i=d-1;i>=0&&m>=0;i--){ if(st[i]<13||(st[i]>=NS&&(st[i]-NS)%2==0)) m=u1(st[i]<13?st[i]:13+(st[i]-NS)/2,m); else if(st[i]<69){ int z=st[i]-13; m=z/14%2==0?b2(z/28,m,gv[i]):b2(z/28,gv[i],m); } } for(int i=c->np-1;i>=0&&m>=0;i--){ if(c->hn[i]==0) m=u1(c->op[i],m); else { I g=evalc(code+c->hs[i],c->hn[i],x); m=c->sd[i]==0?b2(c->op[i]-100,m,g):b2(c->op[i]-100,g,m); } } return m; }
int holds(int c,const int*st,int d,int r){ nver++; const Cx*k=X+c; int p=k->prob; for(int i=0;i<pq[p];i++) if(whole(k,st,d,r,px[p][i])!=py[p][i]) return 0; return 1; }
// every middle row (single values) of open problems against the shelf. out: (row, shelf row) of the first that holds on all of its problem's answers
int direct(const I*T,const int*cxi,int n,int minp,const uint8_t*open_,int*out,int cap){ int k=0; uint8_t done[64]={0}; static int hit[4096]; for(int i=0;i<n&&k<cap;i++){ int p=X[cxi[i]].prob; if(!open_[p]||done[p]) continue; uint16_t c[W]; I v[W]; int m=0; for(int u=0;u<W;u++){ c[u]=T[(size_t)i*W+u]>=0; if(c[u]) v[m++]=T[(size_t)i*W+u]; } int h=meet(c,v,minp,hit,HITS); for(int j=0;j<h;j++) if(holds(cxi[i],0,0,hit[j])){ out[2*k]=i; out[2*k+1]=hit[j]; k++; done[p]=1; break; } } return k; }
// all steps of one state: child[NS] = state or <0; meets the shelf at once. found: up to cap (child state, context, shelf row)
int expand(int si,int minp,const int*cxs,int ncx,const uint8_t*open_,int*child,int*found,int cap){ int k=0; static int hit[4096]; for(int s=0;s<NS+2*nru;s++){ child[s]=-1; if(s<NS){ int g=s<13?s+1:s<69?(s-13)%14:s-69+1; if(g&&ban[g-1]) continue; } nstep++; int c=peel(si,s,minp); if(c>=0&&S[c].h==S[si].h){ drop(c); c=-2; } child[s]=c; if(c<0) continue; int st[16]; int d=steps(c,st); int h=meet(S[c].b->c,S[c].b->v,minp,hit,HITS); thin(c); for(int i=0;i<ncx&&k<cap;i++){ if(!open_[X[cxs[i]].prob]) continue; for(int j=0;j<h;j++) if(holds(cxs[i],st,d,hit[j])){ found[3*k]=c; found[3*k+1]=cxs[i]; found[3*k+2]=hit[j]; k++; break; } } } slim(si); return k; }
int meetroot(int si,int minp,const int*cxs,int ncx,const uint8_t*open_,int*found,int cap){ static int hit[4096]; int k=0,h=meet(S[si].b->c,S[si].b->v,minp,hit,HITS); for(int i=0;i<ncx&&k<cap;i++){ if(!open_[X[cxs[i]].prob]) continue; for(int j=0;j<h;j++) if(holds(cxs[i],0,0,hit[j])){ found[3*k]=si; found[3*k+1]=cxs[i]; found[3*k+2]=hit[j]; k++; break; } } return k; }
int64_t nsteps(){ return nstep; }
#include "facts.c"
void factsid(int u,I v,float*f){ facts(ar+of[u],ln[u],ar+of[v],ln[v],f); }
// everything a policy may see of a state: average and largest facts (weight 1/size of the set, at most 4 of a set), and six exact counts
int seen(int si,uint8_t*pu,I*pv,float*w){ return entries(si,4,pu,pv,w,SHORT); }
void factsmany(const uint8_t*u,const I*v,int n,float*f){ for(int i=0;i<n;i++) factsid(u[i],v[i],f+(size_t)i*NF); }
// which rows of T agree with the row q on at least m shared places
int agreeing(const I*T,int n,const I*q,int m,int*out,int cap){ int p[W],k=0,c=0; for(int u=0;u<W;u++) if(q[u]>=0) p[k++]=u; for(int i=0;i<n&&c<cap;i++){ const I*r=T+(size_t)i*W; int s=0,j=0; for(;j<k;j++){ I v=r[p[j]]; if(v<0) continue; if(v!=q[p[j]]) break; s++; } if(j==k&&s>=m) out[c++]=i; } return c; }
