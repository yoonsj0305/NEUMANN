// for every table of one problem: the strongest full agreement (>= m shared places) with any table of another problem, and a sample of agreeing pairs
#include <stdint.h>
long agg(const int16_t*A,long na,const int16_t*B,long nb,int w,int m,const float*bits,float*best,int32_t*cnt,int32_t*pair,long cap,uint64_t seed){
  long n=0,seen=0; uint64_t r=seed|1;
  for(long i=0;i<na;i++){ const int16_t*a=A+i*w; const float*bt=bits+i*w; int p[256],k=0; for(int u=0;u<w;u++) if(a[u]>=0) p[k++]=u; best[i]=0; cnt[i]=0;
    for(long j=0;j<nb;j++){ const int16_t*b=B+j*w; int s=0,q=0; float t=0; for(;q<k;q++){ int v=b[p[q]]; if(v<0) continue; if(v!=a[p[q]]) break; s++; t+=bt[p[q]]; }
      if(q==k&&s>=m){ cnt[i]++; if(t>best[i]) best[i]=t; seen++; r^=r<<13; r^=r>>7; r^=r<<17; long z=n<cap?n:(long)(r%seen); if(z<cap){ pair[2*z]=i; pair[2*z+1]=j; if(n<cap) n++; } } } }
  return n; }
