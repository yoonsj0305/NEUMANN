/* Prototype v1: one computation shared by the exact substrate and the learned one.
   exact side   makes columns (values of partial structures on the shown rows), joins them, inverts the target, checks equality
   learned side reads a column together with the target and says how likely the column is a part of the law; only that decides which columns are carried on
   mode 0 learned score, 1 none (shortest first: classical bottom-up search with the same inverse step), 2 random. Everything else is identical. */
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include <math.h>
#define BND 1000000000000000LL
#define NR 13
typedef int64_t I;
static uint64_t S=88172645463325252ULL; static inline uint32_t rnd(void){S^=S<<13;S^=S>>7;S^=S<<17;return (uint32_t)(S>>32);} static inline int R(int n){return (int)(((uint64_t)rnd()*n)>>32);}
static inline int ap(int o,I x,I y,I*r){I v;switch(o){case 0:v=x+1;break;case 1:v=x>0?x-1:0;break;case 2:v=2*x;break;case 3:v=x>>1;break;case 4:if(x>31622776)return 0;v=x*x;break;case 5:v=x+y;break;case 6:v=x>y?x-y:0;break;
 case 7:{I q;if(__builtin_mul_overflow(x,y,&q)||q>BND)return 0;v=q;break;}case 8:if(!y)return 0;v=x/y;break;case 9:if(!y)return 0;v=x%y;break;case 10:v=x>y?x:y;break;default:v=x<y?x:y;}if(v>BND)return 0;*r=v;return 1;}
static int nc,car[24],clen[24],cb[24][64],cops[24];      /* verified concepts: postfix, 0-11 operations, 12-15 leaves, 16-17 holes */
void set_lib(int n,const int*a,const int*l,const int*b){nc=n;for(int i=0;i<n;i++){car[i]=a[i];clen[i]=l[i];memcpy(cb[i],b+64*i,256);cops[i]=0;for(int k=0;k<l[i];k++)cops[i]+=cb[i][k]<12;}}
static inline int con(int c,const I*L,I x,I y,I*r){I st[32];int s=0;for(int k=0;k<clen[c];k++){int o=cb[c][k];if(o<5){if(!ap(o,st[s-1],0,&st[s-1]))return 0;}else if(o<12){if(!ap(o,st[s-2],st[s-1],&st[s-2]))return 0;s--;}else st[s++]=o<16?L[o-12]:o==16?x:y;}*r=st[0];return 1;}
/* ---------- what the net sees of one column, per row */
#define NF 43
static float LT[4096];static int lti=0;static inline float l2(I v){if(!lti){for(int i=0;i<4096;i++)LT[i]=log2f(1+i);lti=1;}if(v<4096)return LT[v];int s=63-__builtin_clzll((uint64_t)v)-11;return LT[v>>s]+s;}
static inline float cl(float x,float a){return x>a?a:x<-a?-a:x;}
static void feat(const I*r,I z,I y,float*f){ /* r: x r1 r2 r3 */
 float ly=l2(y),lz=l2(z),l[4];int k=0;for(int i=0;i<4;i++)l[i]=l2(r[i]);I d=y-z,u=d<0?-d:d;float lu=l2(u);
 f[k++]=lz/16;f[k++]=ly/16;f[k++]=(lz<4?lz:4)/2;f[k++]=(ly<4?ly:4)/2;for(int i=0;i<4;i++)f[k++]=l[i]/16;
 f[k++]=d>0?1:d<0?-1:0;f[k++]=(d<0?-lu:lu)/16;f[k++]=cl(ly-lz,6)/3;f[k++]=d==0;f[k++]=u==1;f[k++]=u==2;f[k++]=(u<4?u:4)/2.f;
 f[k++]=z?(y%z==0):-1;f[k++]=y?(z%y==0):-1;for(int i=0;i<4;i++)f[k++]=d==r[i]?1:-d==r[i]?-1:0;for(int i=0;i<4;i++)f[k++]=cl(lu-l[i],4)/2;
 f[k++]=(y&1)==(z&1);f[k++]=y%3==z%3;f[k++]=z&1;f[k++]=y&1;I q=z?y/z:0;f[k++]=(q<4?q:4)/2.f;f[k++]=l2(z?y%z:0)/16;f[k++]=cl(ly-2*lz,6)/3;f[k++]=cl(ly-lz-l[1],6)/3;f[k++]=cl(ly-lz-l[2],6)/3;f[k++]=cl(ly-lz-l[0],6)/3;f[k++]=cl(ly-lz-l[3],6)/3;
 for(int i=0;i<4;i++)f[k++]=z>r[i]?1:z<r[i]?-1:0;f[k++]=cl(lz-l[1],4)/2;f[k++]=y>r[1]?1:y<r[1]?-1:0;f[k++]=y>r[2]?1:y<r[2]?-1:0;}
/* ---------- the net: row map -> mean and max over rows -> score */
#define W1 48
#define W2 48
static float A1[W1][NF],b1[W1],A2[W1][W1],b2[W1],A3[W2][2*W1],b3[W2],A4[W2],b4;
void set_net(const float*p){float*D[]={&A1[0][0],b1,&A2[0][0],b2,&A3[0][0],b3,A4,&b4};int n[]={W1*NF,W1,W1*W1,W1,W2*2*W1,W2,W2,1};for(int i=0;i<8;i++){memcpy(D[i],p,n[i]*4);p+=n[i];}}
int net_size(void){return W1*NF+W1+W1*W1+W1+W2*2*W1+W2+W2+1;} int nfeat(void){return NF;} int width(void){return W1;}
static float score(const I*rows,const I*z,const I*y,int n){float g[2*W1];for(int i=0;i<W1;i++){g[i]=0;g[W1+i]=-1e9f;}
 for(int m=0;m<n;m++){float f[NF],h[W1],e[W1];feat(rows+4*m,z[m],y[m],f);for(int i=0;i<W1;i++){float s=b1[i];for(int j=0;j<NF;j++)s+=A1[i][j]*f[j];h[i]=s>0?s:0;}
  for(int i=0;i<W1;i++){float s=b2[i];for(int j=0;j<W1;j++)s+=A2[i][j]*h[j];e[i]=h[i]+(s>0?s:0);}for(int i=0;i<W1;i++){g[i]+=e[i]/n;if(e[i]>g[W1+i])g[W1+i]=e[i];}}
 float o=b4;for(int i=0;i<W2;i++){float s=b3[i];for(int j=0;j<2*W1;j++)s+=A3[i][j]*g[j];if(s>0)o+=A4[i]*s;}return o;}
/* ---------- self-made lessons: a random law, a true part of it or a random other structure on the same rows */
typedef struct{int op,a,b;}N; static inline int ar(int t){return t<5?1:t<12?2:t<18?0:car[t-18];}
static int mk(N*T,int*n,int k,int useL){int i=(*n)++;if(k==0){T[i]=(N){12+R(4),-1,-1};return i;}int t=R(12);if(useL&&nc&&R(2)){int c=R(nc);if(car[c]>0)t=18+c;}T[i]=(N){t,-1,-1};if(ar(t)==1)T[i].a=mk(T,n,k-1,useL);else{int l=R(k);int a=mk(T,n,l,useL),b=mk(T,n,k-1-l,useL);T[i].a=a;T[i].b=b;}return i;}
static int ev(N*T,int i,const I*L,I*val){int t=T[i].op;if(t>=12&&t<16){val[i]=L[t-12];return 1;}I x=0,y=0;int n=ar(t);if(!ev(T,T[i].a,L,val))return 0;x=val[T[i].a];if(n>1){if(!ev(T,T[i].b,L,val))return 0;y=val[T[i].b];}return t<12?ap(t,x,y,&val[i]):con(t-18,L,x,y,&val[i]);}
void lessons(uint64_t seed,int B,int kmin,int kmax,float*X,float*Y){S=seed*0x9E3779B97F4A7C15ULL+88172645463325252ULL;for(int i=0;i<20;i++)rnd();
 for(int b=0;b<B;){N T[64];int n=0;mk(T,&n,kmin+R(kmax-kmin+1),1);I v[16],val[NR][64],L[NR][4];for(int i=0;i<3;i++)v[i]=R(6);int off=R(2),ok=1;for(int m=3;m<16&&ok;m++){I*l=L[m-3];l[0]=off+m;l[1]=v[m-1];l[2]=v[m-2];l[3]=v[m-3];ok=ev(T,0,l,val[m-3]);v[m]=val[m-3][0];}if(!ok)continue;
  int d=0;for(int i=0;i<16;i++){int q=1;for(int j=0;j<i;j++)if(v[j]==v[i]){q=0;break;}d+=q;}if(d<5)continue;int in[64],z=0;for(int i=1;i<n;i++)if(ar(T[i].op)>0)in[z++]=i;if(!z)continue;
  for(int s=0;s<4&&b<B;s++){I c[NR];int pos=s&1;if(pos){int i=in[R(z)];for(int m=0;m<NR;m++)c[m]=val[m][i];}else{N Q[64];I w[NR][64];int q=0,g=1;mk(Q,&q,1+R(4),1);for(int m=0;m<NR&&g;m++){g=ev(Q,0,L[m],w[m]);c[m]=w[m][0];}if(!g)continue;for(int i=1;i<n&&!pos;i++)if(ar(T[i].op)>0){int e=1;for(int m=0;m<NR;m++)if(val[m][i]!=c[m]){e=0;break;}pos=e;}}
   int e=1;for(int m=0;m<NR;m++)if(c[m]!=v[m+3]){e=0;break;}if(e)continue;for(int m=0;m<NR;m++)feat(L[m],c[m],v[m+3],X+((long)b*NR+m)*NF);Y[b]=pos;b++;}}}
/* ---------- the weave */
typedef struct{int op,a,b,k;float s;}C; static I*val;static C*cl_;static int*ht;static int cap=0,hm;
static inline uint64_t hs(const I*z,int n){uint64_t h=1469598103934665603ULL;for(int i=0;i<n;i++){h^=(uint64_t)z[i];h*=0x9E3779B97F4A7C15ULL;h^=h>>29;}return h;}
static int find(const I*z,int n){uint64_t h=hs(z,n)&hm;while(ht[h]>=0){if(!memcmp(val+(long)ht[h]*NR,z,n*8))return ht[h];h=(h+1)&hm;}return -1;}
static int put(const I*z,int n,int id){uint64_t h=hs(z,n)&hm;while(ht[h]>=0){if(!memcmp(val+(long)ht[h]*NR,z,n*8))return 0;h=(h+1)&hm;}ht[h]=id;memcpy(val+(long)id*NR,z,n*8);return 1;}
static int wr(int i,int*o,int*p){if(*p>400)return 0;C*c=cl_+i;if(c->op>=12&&c->op<16){o[(*p)++]=c->op;return 1;}o[(*p)++]=c->op;if(!wr(c->a,o,p))return 0;return c->b<0||wr(c->b,o,p);}
static int cmpf(const void*a,const void*b){float x=cl_[*(int*)a].s,y=cl_[*(int*)b].s;return x<y?1:x>y?-1:*(int*)a-*(int*)b;}
/* rows n x 4, target y; keep W columns per level, up to K levels, at most M columns in all; out: prefix tokens; returns length, 0 if none. stat: columns made, columns read by the net */
int weave(int n,const I*rows,const I*y,int W,int K,int M,int mode,uint64_t seed,int*out,I*stat){S=seed*0x9E3779B97F4A7C15ULL+1;for(int i=0;i<9;i++)rnd();
 if(M>cap){free(val);free(cl_);free(ht);cap=M;val=malloc((long)(M+8)*NR*8);cl_=malloc((long)(M+8)*sizeof(C));hm=1;while(hm<4*M)hm*=2;ht=malloc(hm*4L);hm--;}memset(ht,255,(hm+1)*4L);
 int N_=0;static int keep[16][20000];int nk[16]={0};int Tn=0;I T[4][NR];int Tu[4];memcpy(T[Tn],y,n*8);Tu[Tn++]=-1;{int g=1;for(int m=0;m<n;m++){T[Tn][m]=y[m]-1;g&=y[m]>0;}if(g)Tu[Tn++]=0;g=1;for(int m=0;m<n;m++){T[Tn][m]=y[m]/2;g&=!(y[m]&1);}if(g)Tu[Tn++]=2;g=1;for(int m=0;m<n;m++){I q=(I)(sqrt((double)y[m])+.5);T[Tn][m]=q;g&=q*q==y[m];}if(g)Tu[Tn++]=4;}
 stat[0]=stat[1]=0;for(int l=0;l<4;l++){I z[NR];for(int m=0;m<n;m++)z[m]=rows[4*m+l];if(put(z,n,N_)){cl_[N_]=(C){12+l,-1,-1,0,0};keep[0][nk[0]++]=N_++;}}
 int hit=find(y,n);if(hit>=0){int p=0;wr(hit,out,&p);return p;}
 for(int k=1;k<=K;k++){int s0=N_;
  #define NEW(OP,A,B) {stat[0]++;if(N_<M&&put(z,n,N_)){cl_[N_]=(C){OP,A,B,k,0};if(!memcmp(z,y,n*8)){int p=0;wr(N_,out,&p);return p;}N_++;}}
  for(int i=0;i<nk[k-1];i++){int a=keep[k-1][i];const I*x=val+(long)a*NR;for(int o=0;o<5;o++){I z[NR];int g=1;for(int m=0;m<n&&g;m++)g=ap(o,x[m],0,z+m);if(g)NEW(o,a,-1)}for(int c=0;c<nc;c++)if(car[c]==1){I z[NR];int g=1;for(int m=0;m<n&&g;m++)g=con(c,rows+4*m,x[m],0,z+m);if(g)NEW(18+c,a,-1)}}
  for(int i=0;i<k;i++)for(int u=0;u<nk[i];u++)for(int v=0;v<nk[k-1-i];v++){int a=keep[i][u],b=keep[k-1-i][v];const I*x=val+(long)a*NR,*w=val+(long)b*NR;for(int o=5;o<12;o++){if((o==5||o==7||o>9)&&(i>k-1-i||(i==k-1-i&&a>b)))continue;I z[NR];int g=1;for(int m=0;m<n&&g;m++)g=ap(o,x[m],w[m],z+m);if(g)NEW(o,a,b)}
    for(int c=0;c<nc;c++)if(car[c]==2){I z[NR];int g=1;for(int m=0;m<n&&g;m++)g=con(c,rows+4*m,x[m],w[m],z+m);if(g)NEW(18+c,a,b)}}
  /* inversion: which partner would complete the target? */
  for(int t=0;t<Tn;t++)for(int i=s0;i<N_;i++){const I*x=val+(long)i*NR;I z[NR];int g,j,op=-1,sw=0;for(int q=0;q<6&&op<0;q++){g=1;for(int m=0;m<n&&g;m++){I A=T[t][m],X=x[m];switch(q){case 0:z[m]=A-X;g=z[m]>=0;break;case 1:z[m]=A+X;g=z[m]<=BND;break;case 2:z[m]=X-A;g=z[m]>=0&&A>0;break;case 3:g=X>0&&A%X==0;z[m]=X?A/X:0;break;case 4:g=A>0&&X>0&&X%A==0;z[m]=A?X/A:0;break;default:g=X>A;z[m]=X-A;g=0;}}
     if(!g)continue;j=find(z,n);if(j<0)continue;if(q==0){op=5;}else if(q==1){op=6;sw=1;}else if(q==2)op=6;else if(q==3)op=7;else if(q==4)op=8;
     int e=N_;cl_[e]=(C){op,sw?j:i,sw?i:j,k,0};if(Tu[t]>=0){cl_[e+1]=(C){Tu[t],e,-1,k,0};e++;}int p=0;return wr(e,out,&p)?p:0;}}
  if(N_>=M)break;int cnt=N_-s0;static int ix[4000000];for(int i=0;i<cnt;i++){ix[i]=s0+i;cl_[s0+i].s=0;}
  if(cnt>W){if(mode==0){for(int i=0;i<cnt;i++)cl_[s0+i].s=score(rows,val+(long)(s0+i)*NR,y,n);stat[1]+=cnt;}else if(mode==2)for(int i=0;i<cnt;i++)cl_[s0+i].s=rnd();if(mode!=1)qsort(ix,cnt,4,cmpf);}
  nk[k]=cnt<W?cnt:W;if(nk[k]>20000)nk[k]=20000;memcpy(keep[k],ix,nk[k]*4);if(!nk[k])break;}
 return 0;}
/* scores of given columns (for tests) */
void scores(int n,const I*rows,const I*y,int c,const I*z,float*o){for(int i=0;i<c;i++)o[i]=score(rows,z+i*n,y,n);}
