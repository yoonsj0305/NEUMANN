// the 60 exact facts about a place u and its value v: the same as neural/i0/peel.py pairf, only faster
#include <stdint.h>
#include <string.h>
#define NF 60
static int eq(const uint8_t*a,int la,const uint8_t*b,int lb){ return la==lb&&!memcmp(a,b,la); }
static int sub(const uint8_t*a,int la,const uint8_t*b,int lb){ int i=0; for(int j=0;j<lb&&i<la;j++) i+=a[i]==b[j]; return i==la; }
static int cset(const uint8_t*a,int l){ int s=0; for(int i=0;i<l;i++) s|=1<<a[i]; return s; }
static void one(const uint8_t*a,int la,const uint8_t*b,int lb,float*f){ for(int d=0;d<4;d++) f[d]=la&&lb&&((b[0]-a[0])&3)==d; }
void facts(const uint8_t*u,int lu,const uint8_t*v,int lv,float*f){ uint8_t r[64],w[128],z[64]; int n=0,k=0; int hu[4]={0},hv[4]={0}; for(int i=0;i<lu;i++){ r[i]=u[lu-1-i]; hu[u[i]]++; } for(int i=0;i<lv;i++){ hv[v[i]]++; z[i]=v[lv-1-i]; }
#define P(x) f[k++]=(float)(x)
 P(lu==0);P(lu==1);P(lu==2);P(lu==3);P(lv==0);P(lv==lu);P(lv==2*lu);P(lv>lu);P((lv<16?lv:16)/8.);{ double q=(double)lv/(lu>1?lu:1); P((q<8?q:8)/4); }
 P(eq(v,lv,u,lu));P(eq(v,lv,r,lu)); n=0; for(int s=0;s<4;s++) for(int i=0;i<hu[s];i++) w[n++]=s; P(eq(v,lv,w,n)); memcpy(w,u,lu); memcpy(w+lu,u,lu); P(eq(v,lv,w,2*lu)); for(int i=0;i<lu;i++) w[2*i]=w[2*i+1]=u[i]; P(eq(v,lv,w,2*lu)); { int s=0; n=0; for(int i=0;i<lu;i++) if(!(s>>u[i]&1)){ s|=1<<u[i]; w[n++]=u[i]; } } P(eq(v,lv,w,n));
 P(lv>=lu&&!memcmp(v,u,lu));P(lu?(lv>=lu&&!memcmp(v+lv-lu,u,lu)):lv==0);P(lv>=lu&&!memcmp(v,r,lu));P(lv<=lu&&!memcmp(u,v,lv));P(lv<=lu&&!memcmp(u+lu-lv,v,lv)); int same=!memcmp(hu,hv,sizeof hu); P(same); int su=cset(u,lu),sv=cset(v,lv); P(su==sv);P((sv&~su)==0);P((su&~sv)==0);P(sub(u,lu,v,lv));P(sub(v,lv,u,lu));P(eq(v,lv,z,lv)); { int o=1; for(int i=1;i<lv;i++) o&=v[i-1]<=v[i]; P(o); } P(__builtin_popcount(sv)<=1);P(__builtin_popcount(sv)/4.);
 for(int s=0;s<4;s++) P((double)hv[s]/(lv>1?lv:1)); for(int s=0;s<4;s++) P((double)hu[s]/(lu>1?lu:1)); { int a[4],b[4]; memcpy(a,hu,16); memcpy(b,hv,16); for(int i=0;i<4;i++) for(int j=i+1;j<4;j++){ int t; if(a[j]<a[i]){t=a[i];a[i]=a[j];a[j]=t;} if(b[j]<b[i]){t=b[i];b[i]=b[j];b[j]=t;} } P(!memcmp(a,b,16)); } for(int d=1;d<4;d++){ int s=0; for(int i=0;i<lu;i++) s|=1<<((u[i]+d)&3); P(lv>0&&lu>0&&s==sv); }
 one(u,lu,v,lv,f+k); k+=4; one(r,lu,z,lv,f+k); k+=4; one(r,lu,v,lv,f+k); k+=4; { int c=0; for(int i=1;i<lv;i++) c+=v[i]==v[i-1]; P((double)c/(lv>2?lv-1:1)); } P(lv%2==0);P(lv>=2&&!memcmp(v,v+lv-lv/2,lv/2)); { int o=lv>=2&&lv%2==0; for(int i=0;o&&i<lv;i+=2) o&=v[i]==v[i+1]; P(o); } P(1); }
