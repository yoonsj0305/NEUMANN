/* One cause, exactly, while the others are held. A cause goes round its S kinds of event. G [S][n]: bits won in the observation itself if an event of kind s happens at place i; the law pays or charges for the time since the last one. The best story over all stories. */
#include <math.h>
#include <stdlib.h>
#include <stdint.h>
/* t [n] seconds, seg; lm [S][n] middle of log waiting after kind s at place i, ls [S]; lr log2 of places a second; first: bits for a beginning, miss: for one that was not seen. kind [n]: -1 or s. returns bits; law: bits of the times alone */
double turn(const double*t,const int*seg,int n,int S,const float*G,const float*lm,const float*ls,double lr,double first,double miss,int8_t*kind,double*law){
  double*b=malloc(8ull*n*S),*w=malloc(8ull*n*S),*E=malloc(8ull*(n+1)); int*p=malloc(4ull*n*S),*e=malloc(4ull*(n+1)); E[0]=0; e[0]=-1; int hop=S==1?3:1,a0=0; /* a new beginning keeps its distance from the last end */
  for(int i=0;i<n;i++){ for(int s=0;s<S;s++){ double g=G[(size_t)s*n+i],best=-1e18,lb=0; int from=-1; if(s==0){ double m=lm[(size_t)(S-1)*n+i],y=exp(m-3*ls[S-1]); if(y>.5*exp(m)) y=.5*exp(m); while(a0<i&&(t[a0]<=t[i]-y||seg[a0]!=seg[i])) a0++; best=E[a0]-first; from=e[a0]<0?-1:-2-e[a0]; lb=-first; } int q=(s+S-1)%S; double top=0; { double m=0; (void)m; }
      if(S>1||g>-60){ for(int j=i-1;j>=0&&seg[j]==seg[i];j--){ double x=t[i]-t[j], lx=log(x), z0=(lx-lm[(size_t)q*n+j])/ls[q]; if(z0>5+(hop>1?1.2/ls[q]:0)) { if(x>1.5*exp(lm[(size_t)q*n+j]+5*ls[q])*hop) break; } double v=b[(size_t)q*n+j]; if(v<-1e17) continue; for(int r=1;r<=hop;r++){ double z=(lx-log(r)-lm[(size_t)q*n+j])/ls[q]; if(z*z>36) continue; double l=-.5*z*z/M_LN2-log2(ls[q]*2.5066283*x)-lr; if(l>0) l=0; /* the time alone never earns, it only costs less */ l-=(r-1)*miss; if(v+l>best){ best=v+l; from=j; lb=l; } } } }
      b[(size_t)s*n+i]=best<-1e17?-1e18:best+g; p[(size_t)s*n+i]=from; w[(size_t)s*n+i]=lb; (void)top; }
    double c=b[(size_t)(S-1)*n+i]; if(c>E[i]){ E[i+1]=c; e[i+1]=i; } else { E[i+1]=E[i]; e[i+1]=e[i]; } }
  for(int i=0;i<n;i++) kind[i]=-1; int i=e[n],s=S-1; double L=0; while(i>=0){ kind[i]=s; L+=w[(size_t)s*n+i]; int f=p[(size_t)s*n+i]; if(f==-1) break; if(f<-1){ i=-2-f; s=S-1; } else { i=f; s=(s+S-1)%S; } } *law=L; double r=E[n]; free(b); free(w); free(E); free(p); free(e); return r; }
