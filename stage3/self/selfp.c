/* How well does what is left of a problem foretell itself? Every answer is left out in turn and foretold from the others, all in one step of linear algebra. */
#include <stdint.h>
#include <string.h>
#define NO 12
typedef int (*Get)(int,uint8_t*);
/* row: answer ids at n places (all known); I: inverse kernel n x n. returns how many are foretold exactly */
int foretold(Get getv,const int*row,int n,const float*I){ static float y[128*NO*5],a[128*NO*5]; static int8_t t[128][NO]; static uint8_t ok[128]; uint8_t b[64]; const int D=NO*5; for(int k=0;k<n*D;k++) y[k]=-.2f; for(int i=0;i<n;i++){ int l=getv(row[i],b); ok[i]=l<=NO; for(int j=0;j<NO;j++){ int s=j<l?b[j]:4; t[i][j]=s; y[i*D+5*j+s]=.8f; } }
  memset(a,0,sizeof(float)*n*D); for(int i=0;i<n;i++){ float*q=a+i*D; for(int k=0;k<n;k++){ float w=I[i*n+k]; const float*z=y+k*D; for(int d=0;d<D;d++) q[d]+=w*z[d]; } }
  int r=0; for(int i=0;i<n;i++){ if(!ok[i]) continue; float g=1.f/I[i*n+i]; int good=1; for(int j=0;j<NO&&good;j++){ int m=0; float best=-1e9f; for(int s=0;s<5;s++){ float v=y[i*D+5*j+s]-a[i*D+5*j+s]*g; if(v>best){ best=v; m=s; } } good=m==t[i][j]; if(m==4) break; } r+=good; } return r; }
