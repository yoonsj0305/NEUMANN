// every table of one problem against every table of another (or against written programs): keep pairs that share >= m places and agree on all of them
#include <stdint.h>
long match(const int32_t*A,long na,const int32_t*B,long nb,int w,int m,const float*bits,float need,int64_t*out,float*sc,long cap,int64_t*cnt){
  long n=0; int64_t alive=0;                       // A,B: rows of w places, -1 = unknown. bits: weight of A's value at that place
  for(long i=0;i<na;i++){ const int32_t*a=A+i*w; const float*bt=bits+i*w; int p[256],k=0; for(int u=0;u<w;u++) if(a[u]>=0) p[k++]=u;
    for(long j=0;j<nb;j++){ const int32_t*b=B+j*w; int s=0; float t=0; int q=0; for(;q<k;q++){ int v=b[p[q]]; if(v<0) continue; if(v!=a[p[q]]) break; s++; t+=bt[p[q]]; }
      if(q==k && s>=m){ alive++; if(t>=need && n<cap){ out[2*n]=i; out[2*n+1]=j; sc[n]=t; n++; } } } }
  *cnt=alive; return n; }
