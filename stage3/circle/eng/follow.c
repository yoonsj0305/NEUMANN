/* how far do the smallest machines follow a table? Questions from the shortest; it stops at the first one no machine of the shape can answer together with all before it. */
#include "mach.c"
#include <stdlib.h>
int follow(const uint8_t*ar,const uint32_t*of,const uint8_t*ln,const int*U,const int*Y,const int*o,int n,const int*shapes,int ns,int nb,int64_t budget,int*far_,int*size_){ static uint8_t bx[1<<14],by[1<<14]; static int xo[600],yo[600]; Mach m; 
  for(int i=0;i<n;i++){ int id[600],k=0; for(int j=o[i];j<o[i+1]&&k<512;j++) if(ln[U[j]]) id[k++]=j; for(int a=1;a<k;a++){ int z=id[a],b=a; while(b>0&&(ln[U[id[b-1]]]>ln[U[z]]||(ln[U[id[b-1]]]==ln[U[z]]&&U[id[b-1]]>U[z]))){ id[b]=id[b-1]; b--; } id[b]=z; }
    int a=0,c=0,e=0; xo[0]=yo[0]=0; for(int j=0;j<k;j++){ int lx=ln[U[id[j]]],ly=ln[Y[id[j]]]; if(a+lx>16000||c+ly>16000) break; memcpy(bx+a,ar+of[U[id[j]]],lx); a+=lx; memcpy(by+c,ar+of[Y[id[j]]],ly); c+=ly; e++; xo[e]=a; yo[e]=c; }
    double best=-1e9; far_[i]=0; size_[i]=0; for(int z=0;z<ns;z++){ int each=z>=nb; int64_t nd=0; top=0; if(e) smallest(bx,xo,by,yo,e,each,shapes+2*z,1,budget,&m,1,&nd); int s=shapes[2*z]*shapes[2*z+1]*(each?1:4); double v=2.*yo[top]+top-3.*s; if(v>best){ best=v; far_[i]=top; size_[i]=s; } } }
  return 0; }
