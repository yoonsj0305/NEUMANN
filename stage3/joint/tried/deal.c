/* All causes at once. An observation is a list of marked events. A cause is a small machine: it goes round its kinds of event (one kind: a beat; two: on, off), every kind has a look (mean, spread of the marks) and a law for the time until the next.
   Which cause made which event is decided for all causes together: many ways of dealing out the events are carried along, equal futures are joined, the best are kept. Everything is counted in bits against "nobody made it". */
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#define KM 24
#define CM 2
typedef struct{ double g; float act[CM]; int last[KM]; int8_t kind[KM]; int par; int8_t who,what; } Hyp;
static double look(const float*z,const float*mu,const float*sd,int q){ double s=0; for(int i=0;i<q;i++){ double u=(z[i]-mu[i])/sd[i]; s+=u*u; } return s; }
static int cmp(const void*a,const void*b){ double x=((const Hyp*)a)->g,y=((const Hyp*)b)->g; return x<y?1:x>y?-1:0; }
/* t seconds, seg unbroken stretch, z [n][q], lb [n] log2 density of the marks when nobody made them; rate: events a second. K causes, S[k] kinds, mu,sd [K][2][q], lm,ls [K][2] law of log waiting after kind s; miss: bits paid for an event that was not seen
   step, lev [n][c]: how much the event changed the observation and where it stood after it. What the machines that are on do not account for must not fall below the floor and should be small: the whole is explained, not only its changes. wl: weight of that (0: changes only)
   -> who[n] (-1 nobody), what[n]; returns bits gained by all causes together */
double deal(const double*t,const int*seg,const float*z,const float*lb,int n,int q,double rate,int K,const int*S,const float*mu,const float*sd,const float*lm,const float*ls,double miss,int B,int c,const float*step,const float*lev,const float*flo,const float*tau,double wl,int8_t*who,int8_t*what){
  double cst[KM][2]; for(int k=0;k<K;k++) for(int s=0;s<S[k];s++){ double c=0; for(int i=0;i<q;i++) c-=log2(sd[(k*2+s)*q+i])+.5*log2(2*M_PI); cst[k][s]=c; }
  int cap=B*(2*K+1); Hyp*H=malloc(sizeof(Hyp)*B),*N=malloc(sizeof(Hyp)*cap); int*par=malloc(4ull*n*B); int8_t*w=malloc((size_t)n*B),*u=malloc((size_t)n*B); int h=1; memset(H,0,sizeof(Hyp)); for(int k=0;k<K;k++) H[0].last[k]=-1; double lr=log2(rate);
  for(int i=0;i<n;i++){ if(i&&seg[i]!=seg[i-1]) for(int a=0;a<h;a++) for(int k=0;k<K;k++) { H[a].last[k]=-1; H[a].act[0]=H[a].act[1]=0; } double lk[KM][2]; for(int k=0;k<K;k++) for(int s=0;s<S[k];s++) lk[k][s]=cst[k][s]-.5*look(z+(size_t)i*q,mu+(k*2+s)*q,sd+(k*2+s)*q,q)/M_LN2-lb[i];
    int m=0; for(int a=0;a<h;a++){ N[m]=H[a]; N[m].par=a; N[m].who=-1; N[m].what=0; m++; for(int k=0;k<K;k++) for(int s=0;s<S[k];s++){ double g=lk[k][s]; if(g<-12) continue; int l=H[a].last[k]; if(l<0) g+=-lr-14; /* first time: any moment of about a day */ else { int p=H[a].kind[k]; double x=t[i]-t[l]; if(x<=0) continue; double best=-1e9; if((p+1)%S[k]==s) for(int r=1;r<=(S[k]==1?3:1);r++){ double v=(log(x/r)-lm[k*2+p])/ls[k*2+p], b=-.5*v*v/M_LN2-log2(ls[k*2+p]*2.5066283*x)-(r-1)*miss; if(b>best) best=b; } else { double y=lm[k*2]>lm[k*2+1]?lm[k*2]:lm[k*2+1]; best=-miss-y/M_LN2-2-(x>exp(y)?log2(x/exp(y)):0); } double lost=-miss-16; if(best<lost) best=lost; g+=best-lr; } if(g<-20) continue; Hyp*e=&N[m++]; *e=H[a]; e->g+=g; e->par=a; e->who=k; e->what=s; e->last[k]=i; e->kind[k]=s; if(wl>0&&S[k]==2){ if(l>=0&&H[a].kind[k]==0) for(int d=0;d<c;d++) e->act[d]-=step[(size_t)l*c+d]; if(s==0) for(int d=0;d<c;d++) e->act[d]+=step[(size_t)i*c+d]; } } }
    if(wl>0&&lev[(size_t)i*c]==lev[(size_t)i*c]) for(int a=0;a<m;a++) for(int d=0;d<c;d++){ double v=lev[(size_t)i*c+d]-flo[d], x=v-N[a].act[d], b=15+.06*fabs(N[a].act[d]); if(v<0) v=0; double y=x<0?0:x; double g=2*log2((tau[d]+v)/(tau[d]+y)); if(x<-b){ double o=(-x-b)/b; g=-(o>4?4:o)*2-2; } N[a].g+=wl*g; }
    qsort(N,m,sizeof(Hyp),cmp); int c=0; for(int a=0;a<m&&c<B;a++){ int same=0; for(int b=0;b<c&&!same;b++){ same=1; for(int k=0;k<K;k++) if(N[a].last[k]!=H[b].last[k]||(N[a].last[k]>=0&&N[a].kind[k]!=H[b].kind[k])){ same=0; break; } } if(same) continue; H[c]=N[a]; par[(size_t)i*B+c]=N[a].par; w[(size_t)i*B+c]=N[a].who; u[(size_t)i*B+c]=N[a].what; c++; } h=c; }
  int a=0; double g=n?H[0].g:0; for(int i=n-1;i>=0;i--){ who[i]=w[(size_t)i*B+a]; what[i]=u[(size_t)i*B+a]; a=par[(size_t)i*B+a]; } free(H); free(N); free(par); free(w); free(u); return g; }
