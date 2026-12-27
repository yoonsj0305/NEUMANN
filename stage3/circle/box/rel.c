/* Does a concept foretell a problem? P[s][q]: what concept s says at question q; T[s][q]: what it has really seen there (-1 nothing). M[b][x]: which question program b makes of place x. S[z][x], w[z][x]: answers of the states of the other problems, and how surprising each is.
   Counted only where the concept had not seen the answer. One contradiction of something seen ends it. */
#include <stdint.h>
#include <string.h>
typedef struct{ float score; int s,b,z,hit,new_,same; } O;
int foretell(const int*P,const int*T,int ns,int nq,const int*M,int nb,const int*S,const float*w,int nz,int W,const int*order,float need,O*out,int cap){ int n=0; for(int s=0;s<ns;s++){ const int*p=P+(long)s*nq,*t=T+(long)s*nq; for(int b=0;b<nb;b++){ const int*m=M+(long)b*W; int g[256],h[256]; for(int i=0;i<W;i++){ int q=m[order[i]]; g[i]=q<0?-3:p[q]; h[i]=q<0?-3:t[q]; }
    for(int z=0;z<nz;z++){ const int*a=S+(long)z*W; const float*v=w+(long)z*W; float sc=0; int hit=0,nw=0,same=0,bad=0; for(int i=0;i<W;i++){ int x=order[i],c=a[x]; if(c<0||g[i]==-3) continue; if(h[i]>=0){ if(h[i]!=c){ bad=1; break; } same++; continue; } nw++; if(g[i]==c){ hit++; sc+=v[x]; } if(i==40&&hit<2) { bad=1; break; } } if(bad||nw<20||sc<need) continue;
      if(n<cap) out[n++]=(O){sc,s,b,z,hit,nw,same}; else { int k=0; for(int j=1;j<cap;j++) if(out[j].score<out[k].score) k=j; if(sc>out[k].score) out[k]=(O){sc,s,b,z,hit,nw,same}; } } } } return n; }
