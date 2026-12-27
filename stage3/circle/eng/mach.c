/* Something carried along: one thing from the front, another from the back. What is written for an element depends on the element and on both.
   each=1: the same small machine is kept for every symbol by itself; it only sees `me again` (0) or `somebody else` (1).
   Included by sub.c (to run it) and compiled alone (to find the smallest one that answers a table). */
#include <stdint.h>
#include <string.h>
#define MK 16
#define MJ 8
typedef struct{ int32_t kf,kb,each; uint8_t nf[MK][4],nb[MJ][4],el[MK][MJ][4],es[MK][MJ][4][2]; } Mach;
static int machrun(const Mach*m,const uint8_t*x,int n,uint8_t*o,int cap){ static uint8_t B[4096][4]; if(n>4000) return -1; int k=0; if(!m->each){ int h=0; for(int i=n-1;i>=0;i--){ if(h>=MJ) return -1; B[i][0]=h; h=m->nb[h][x[i]]; } h=0; for(int i=0;i<n;i++){ int a=x[i],b=B[i][0]; if(h>=MK||m->el[h][b][a]>2) return -1; for(int c=0;c<m->el[h][b][a];c++){ if(k>=cap) return -1; o[k++]=m->es[h][b][a][c]; } h=m->nf[h][a]; } return k; }
  uint8_t h[4]={0,0,0,0}; for(int i=n-1;i>=0;i--){ memcpy(B[i],h,4); for(int s=0;s<4;s++) h[s]=h[s]<MJ?m->nb[h[s]][s!=x[i]]:255; } memset(h,0,4); for(int i=0;i<n;i++){ int a=x[i]; if(h[a]>=MK||B[i][a]>=MJ||m->el[h[a]][B[i][a]][0]>2) return -1; for(int c=0;c<m->el[h[a]][B[i][a]][0];c++){ if(k>=cap) return -1; o[k++]=a; } for(int s=0;s<4;s++) h[s]=h[s]<MK?m->nf[h[s]][s!=a]:255; } return k; }
#ifndef INSUB
int machsize(){ return sizeof(Mach); }
int machraw(const Mach*m,const uint8_t*x,int n,uint8_t*o,int cap){ return machrun(m,x,n,o,cap); }
/* the smallest machine that answers every example: undecided cells are decided only when an example needs them, and taken back when it does not work out.
   hb: what is carried from the back at each element of the present example (worked out first) */
static const uint8_t*XX,*YY; static const int*xs,*ys; static int NE,KF,KB,EA; static int64_t nod,maxn; static Mach M; static uint8_t de[MK][MJ][4],df[MK][4],db[MJ][4]; static int uf,ub; static Mach*OUT; static int nout,capo; static uint8_t hb[1<<16];
static int top=0;
static int fwd(int e,int p,int q,int h);
static int back(int e,int p,int h){ if(++nod>maxn) return 2; for(;;){ hb[p]=h; if(p==xs[e]) return fwd(e,xs[e],ys[e],0); int a=XX[p]; if(!db[h][a]){ db[h][a]=1; int r=0,u=ub; for(int t=0;t<=u&&t<KB&&!r;t++){ if(t==u) ub=u+1; M.nb[h][a]=t; r=back(e,p-1,t); if(!r) ub=u; } if(!r) db[h][a]=0; return r; } h=M.nb[h][a]; p--; } }
static int fwd(int e,int p,int q,int h){ if(++nod>maxn) return 2;
  for(;;){ if(p==xs[e+1]){ if(q!=ys[e+1]) return 0; e++; if(e>top) top=e; if(e==NE){ M.kf=uf; M.kb=ub; M.each=EA; OUT[nout++]=M; return nout>=capo; } return back(e,xs[e+1]-1,0); }
    int a=XX[p],b=hb[p],last=p+1==xs[e+1],left=ys[e+1]-q;
    if(!de[h][b][a]){ uint8_t sv[4096]; int n0=xs[e+1]-xs[e]; de[h][b][a]=1; int r=0; static const int ord[3]={1,0,2}; for(int z=0;z<3&&!r;z++){ int l=last?left:ord[z]; if(l>2||l>left){ if(last) break; continue; } M.el[h][b][a]=l; for(int c=0;c<l;c++) M.es[h][b][a][c]=YY[q+c]; if(n0<64) memcpy(sv,hb+xs[e],n0); r=fwd(e,p,q,h); if(n0<64) memcpy(hb+xs[e],sv,n0); if(last) break; } if(!r) de[h][b][a]=0; return r; }
    int l=M.el[h][b][a]; if(l>left) return 0; for(int c=0;c<l;c++) if(M.es[h][b][a][c]!=YY[q+c]) return 0;
    if(last){ p++; q+=l; continue; }
    if(!df[h][a]){ df[h][a]=1; int r=0,u=uf; for(int t=0;t<=u&&t<KF&&!r;t++){ if(t==u) uf=u+1; M.nf[h][a]=t; r=fwd(e,p+1,q+l,t); if(!r) uf=u; } if(!r) df[h][a]=0; return r; }
    q+=l; h=M.nf[h][a]; p++; } }
/* the same for one small machine per symbol: what it carries at an element is worked out by reading the list as `me again` / `somebody else` */
static int goe(int e,int p,int q){ if(++nod>maxn) return 2;
  for(;;){ if(p==xs[e+1]){ if(q!=ys[e+1]) return 0; e++; if(e>top) top=e; if(e==NE){ M.kf=uf; M.kb=ub; M.each=1; OUT[nout++]=M; return nout>=capo; } p=xs[e]; q=ys[e]; continue; }
    int a=XX[p],h=0,b=0,r=0;
    for(int j=xs[e];j<p;j++){ int c=XX[j]!=a; if(!df[h][c]){ df[h][c]=1; int u=uf; for(int t=0;t<=u&&t<KF&&!r;t++){ if(t==u) uf=u+1; M.nf[h][c]=t; r=goe(e,p,q); if(!r) uf=u; } if(!r) df[h][c]=0; return r; } h=M.nf[h][c]; }
    for(int j=xs[e+1]-1;j>p;j--){ int c=XX[j]!=a; if(!db[b][c]){ db[b][c]=1; int u=ub; for(int t=0;t<=u&&t<KB&&!r;t++){ if(t==u) ub=u+1; M.nb[b][c]=t; r=goe(e,p,q); if(!r) ub=u; } if(!r) db[b][c]=0; return r; } b=M.nb[b][c]; }
    int left=ys[e+1]-q; if(!de[h][b][0]){ de[h][b][0]=1; static const int ord[3]={1,0,2}; for(int z=0;z<3&&!r;z++){ if(ord[z]>left) continue; M.el[h][b][0]=ord[z]; r=goe(e,p,q); } if(!r) de[h][b][0]=0; return r; }
    int l=M.el[h][b][0]; if(l>left) return 0; for(int c=0;c<l;c++) if(YY[q+c]!=a) return 0; q+=l; p++; } }
/* shapes are tried from the smallest; returns how many were found for the first shape that works, 0 if none within the budget */
int smallest(const uint8_t*X,const int*xs_,const uint8_t*Y,const int*ys_,int n,int each,const int*shapes,int ns,int64_t budget,Mach*out,int cap,int64_t*nodes){ XX=X; YY=Y; xs=xs_; ys=ys_; NE=n; OUT=out; capo=cap; EA=each; for(int i=0;i<ns;i++){ KF=shapes[2*i]; KB=shapes[2*i+1]; memset(de,0,sizeof de); memset(df,0,sizeof df); memset(db,0,sizeof db); memset(&M,0,sizeof M); memset(M.nf,255,sizeof M.nf); memset(M.nb,255,sizeof M.nb); memset(M.el,3,sizeof M.el);      /* what no example decided stays undecided: the machine then has no answer there */
    uf=ub=1; nout=0; nod=0; maxn=budget; if(each) goe(0,xs[0],ys[0]); else back(0,xs[1]-1,0); *nodes+=nod; if(nout) return nout; } return 0; }
#endif
