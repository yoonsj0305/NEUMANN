/* One cause, exactly, while the others are held. A cause goes round its S kinds of event. G [S][n]: bits won in the observation itself if an event of kind s happens at place i; the law pays or charges for the time since the last one. The best story over all stories. */
#include <math.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
static inline float ln_(float x){ union{ float f; int32_t i; } u={x}; int32_t e=((u.i>>23)&255)-127; u.i=(u.i&0x7fffff)|0x3f800000; float m=u.f; int32_t big=m>1.41421356f; m=big?m*.5f:m; e+=big; float y=(m-1)/(m+1),z=y*y; return e*.69314718f+2*y*(1+z*(.33333333f+z*(.2f+z*(.14285714f+z*.11111111f)))); }
/* t [n] seconds, seg; lm [S][n] middle of log waiting after kind s at place i, ls [S][n] its spread there (a law may expect differently after every event); lr log2 of places a second; first: bits for a beginning, miss: for one that was not seen. kind [n]: -1 or s. returns bits; law: bits of the times alone */
double turn(const double*t,const int*seg,int n,int S,const float*G,const float*lm,const float*ls,double lr,double first,double miss,int8_t*kind,double*law){
  double*b=malloc(8ull*n*S),*w=malloc(8ull*n*S),*E=malloc(8ull*(n+1)); int*p=malloc(4ull*n*S),*e=malloc(4ull*(n+1)); E[0]=0; e[0]=-1; int hop=S==1?3:1,a0=0; float lr_[4]={0,0,.69314718f,1.0986123f}; double far[2]; for(int s=0;s<S;s++){ double m=-1e9; for(int i=0;i<n;i++){ double v=lm[(size_t)s*n+i]+6*ls[(size_t)s*n+i]; if(v>m) m=v; } far[s]=hop*exp(m); } /* a new beginning keeps its distance from the last end */
  for(int i=0;i<n;i++){ for(int s=0;s<S;s++){ double g=G[(size_t)s*n+i],best=-1e18,lb=0; int from=-1; if(s==0){ double m=lm[(size_t)(S-1)*n+i],y=exp(m-3*ls[(size_t)(S-1)*n+i]); if(y>.5*exp(m)) y=.5*exp(m); while(a0<i&&(t[a0]<=t[i]-y||seg[a0]!=seg[i])) a0++; best=E[a0]-first; from=e[a0]<0?-1:-2-e[a0]; lb=-first; } int q=(s+S-1)%S; 
      if(S>1||g>-60){ const float*M=lm+(size_t)q*n; const double*Bq=b+(size_t)q*n; const float*SQ=ls+(size_t)q*n; float c1=-1.3257481f-(float)lr; int lo=i; while(lo>0&&seg[lo-1]==seg[i]) { double x=t[i]-t[lo-1]; if(i-lo>=8&&x>far[q]) break; lo--; }
        for(int j0=i;j0>lo;){ int m=j0-lo>256?256:j0-lo,at=j0-m; float V[256]; double x0=t[i];
          for(int k=0;k<m;k++){ float lx=ln_((float)(x0-t[at+k])); float bestr=-1e9f,sq=SQ[at+k],c0=c1-ln_(sq)*1.44269504f; for(int r=1;r<=hop;r++){ float z=(lx-lr_[r]-M[at+k])/sq, l=-.72134752f*z*z-lx*1.44269504f+c0; l=l>0?0:l; l=z*z>36?-1e9f:l-(r-1)*(float)miss; bestr=l>bestr?l:bestr; } V[k]=bestr; }
          for(int k=m-1;k>=0;k--) if(V[k]>-1e8f){ double v=Bq[at+k]; if(v<-1e17) continue; if(v+V[k]>best){ best=v+V[k]; from=at+k; lb=V[k]; } } j0=at; } }
      b[(size_t)s*n+i]=best<-1e17?-1e18:best+g; p[(size_t)s*n+i]=from; w[(size_t)s*n+i]=lb; }
    double c=b[(size_t)(S-1)*n+i]; if(c>E[i]){ E[i+1]=c; e[i+1]=i; } else { E[i+1]=E[i]; e[i+1]=e[i]; } }
  for(int i=0;i<n;i++) kind[i]=-1; int i=e[n],s=S-1; double L=0; while(i>=0){ kind[i]=s; L+=w[(size_t)s*n+i]; int f=p[(size_t)s*n+i]; if(f==-1) break; if(f<-1){ i=-2-f; s=S-1; } else { i=f; s=(s+S-1)%S; } } *law=L; double r=E[n]; free(b); free(w); free(E); free(p); free(e); return r; }
