/* every program of the language, looked at as a way of putting the past into a few kinds. rows [m][w]: what program g says of context u. N [w][4]: how often each of four things came next after context u.
   bits saved by telling `next` through g's kinds instead of not looking at the past at all (every kind learns its own chances as it goes; nothing is assumed) */
#include <math.h>
#include <stdlib.h>
#include <string.h>
static double lg[1<<16]; static int up=0;
static double dm(const int*n){ int s=n[0]+n[1]+n[2]+n[3]; return lg[s*2+4]-lg[4]-(lg[n[0]*2+1]+lg[n[1]*2+1]+lg[n[2]*2+1]+lg[n[3]*2+1]-4*lg[1]); }   /* -ln chance, half a count each: lg[k]=lgamma(k/2) */
void scoreall(const int*rows,int m,int w,const int*N,int np,float*out,int*kinds){ if(!up){ for(int k=1;k<1<<16;k++) lg[k]=lgamma(k*.5); up=1; } for(int g=0;g<m;g++) out[g]=0; for(int g=0;g<m;g++) kinds[g]=0;
  for(int p=0;p<np;p++){ const int*M=N+(size_t)p*w*4; int act[256],na=0,T[4]={0}; for(int u=0;u<w;u++){ int s=0; for(int a=0;a<4;a++){ s+=M[u*4+a]; T[a]+=M[u*4+a]; } if(s) act[na++]=u; } double z0=dm(T);
    for(int g=0;g<m;g++){ const int*r=rows+(size_t)g*w; int v[256],c[256][4],k=0; for(int i=0;i<na;i++){ int x=r[act[i]],j=0; while(j<k&&v[j]!=x) j++; if(j==k){ v[k]=x; memset(c[k],0,16); k++; } const int*q=M+act[i]*4; c[j][0]+=q[0]; c[j][1]+=q[1]; c[j][2]+=q[2]; c[j][3]+=q[3]; } double z=0; for(int j=0;j<k;j++) z+=dm(c[j]); out[g]+=(z0-z)/M_LN2; if(k>kinds[g]) kinds[g]=k; } } }
