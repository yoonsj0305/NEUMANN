// goals with unknown parts, the 677 inverse steps, features of a goal, the learned substrate's forward pass, closing a goal in the bank
#include "base.hpp"
#include <immintrin.h>
const int NQ=84,NT_=8,NA=NT_*NQ+5; enum{T_ADD,T_SUBL,T_SUBR,T_MUL,T_DIVL,T_DIVR,T_MAX,T_MIN};
struct QD{int o,a,b;}; static vector<QD> Qdef(){vector<QD>q;for(int i=0;i<4;i++)q.push_back({-1-i,-1,-1});for(int o=0;o<5;o++)for(int i=0;i<4;i++)q.push_back({o,i,-1});for(int o:{ADD,MUL,MAX,MIN})for(int i=0;i<4;i++)for(int j=i+1;j<4;j++)q.push_back({o,i,j});for(int o:{SUB,DIV,MOD})for(int i=0;i<4;i++)for(int j=0;j<4;j++)if(i!=j)q.push_back({o,i,j});return q;}
static const vector<QD> QQ=Qdef();
struct Obs{int m;alignas(64) D c[4][LM];alignas(64) D q[NQ][LM];bool ok[NQ];int same[NQ];   // side quantities and which are equal in value
 void fill(){for(int i=0;i<NQ;i++){auto&d=QQ[i];if(d.o<0){memcpy(q[i],c[-1-d.o],sizeof(D)*LM);ok[i]=true;}else if(d.b<0)ok[i]=un(d.o,c[d.a],q[i],m);else ok[i]=bi(d.o,c[d.a],c[d.b],q[i],m);same[i]=i;if(ok[i])for(int j=0;j<i;j++)if(ok[j]&&!memcmp(q[i],q[j],m*8)){same[i]=j;break;}}}};
struct Goal{alignas(64) D lo[LM],hi[LM];};
static inline bool stepq(int m,const D*q,const Goal&g,int t,Goal&r){for(int i=0;i<m;i++){D l=g.lo[i],h=g.hi[i],z=q[i],L,H;bool inf=h>=BIG;switch(t){
   case T_ADD:L=max(0.,l-z);H=inf?BIG:h-z;break; case T_SUBL:L=l>0?l+z:0;H=inf?BIG:h+z;break; case T_SUBR:if(z<l)return false;H=l>0?z-l:BIG;L=inf?0:max(0.,z-h);break;
   case T_MUL:if(z==0){if(l>0)return false;L=0;H=BIG;}else{L=ceil(l/z);while(L*z<l)L++;H=inf?BIG:floor(h/z);while(H<BIG&&H*z>h)H--;}break;
   case T_DIVL:if(z<=0)return false;L=l*z;H=inf?BIG:h*z+z-1;break; case T_DIVR:L=inf?1:floor(z/(h+1))+1;H=l>0?floor(z/l):BIG;break;
   case T_MAX:if(z>h)return false;L=z>=l?0:l;H=h;break; default:if(z<l)return false;L=l;H=z<=h?BIG:h;}
   H=min(H,BIG);if(!(L<=H))return false;r.lo[i]=L;r.hi[i]=H;}return true;}
static inline bool step(const Obs&O,const Goal&g,int act,Goal&r){int m=O.m;bool ok=true;if(act>=NT_*NQ){int u=act-NT_*NQ;for(int i=0;i<m;i++){D l=g.lo[i],h=g.hi[i],L,H;switch(u){case INC:L=max(0.,l-1);H=h>=BIG?BIG:h-1;break;case DEC:L=l>0?l+1:0;H=h>=BIG?BIG:h+1;break;case DBL:L=ceil(l*.5);H=h>=BIG?BIG:floor(h*.5);break;case HALF:L=2*l;H=h>=BIG?BIG:2*h+1;break;default:L=ceil(sqrt(l));while(L*L<l)L++;while(L>0&&(L-1)*(L-1)>=l)L--;if(h>=BIG)H=BIG;else{H=floor(sqrt(h));while(H*H>h)H--;while((H+1)*(H+1)<=h)H++;}}
   H=min(H,BIG);if(!(L<=H)){ok=false;break;}r.lo[i]=L;r.hi[i]=H;}}
 else{int t=act/NQ,k=act%NQ;if(!O.ok[k])return false;return stepq(m,O.q[k],g,t,r);}return ok;}
static inline int exact(const Goal&g,int m,int*idx){int n=0;for(int i=0;i<m;i++)if(g.lo[i]==g.hi[i])idx[n++]=i;return n;}
static inline uint64_t gh(const Goal&g,int m){return hv(g.lo,m)*0x9E3779B97F4A7C15ull^hv(g.hi,m);}
// ---- what the substrate sees of one row
const int NF=104; static inline float lg(D v){return (float)log2(1+v);} static inline float sl(D v){return v<0?-(float)log2(1-v):(float)log2(1+v);} static inline bool sqr(D v){if(v<0)return false;D r=round(sqrt(v));return r*r==v;}
static void feats(const Obs&O,const Goal&g,float*F){int m=O.m;for(int i=0;i<m;i++){float*f=F+i*NF;memset(f,0,4*NF);int n=0;D y=g.lo[i];bool ex=g.lo[i]==g.hi[i],inf=g.hi[i]>=BIG;D v[5]={O.c[0][i],O.c[1][i],O.c[2][i],O.c[3][i],y};
  for(int k=0;k<5;k++){D a=v[k];int64_t z=(int64_t)a;f[n++]=lg(a)/16;f[n++]=z&1;f[n++]=z%3==0;f[n++]=a==0;f[n++]=a==1;f[n++]=(float)min(a,8.)/8;f[n++]=sqr(a);}
  f[n++]=ex;f[n++]=inf;f[n++]=inf?1.5f:lg(g.hi[i])/16;f[n++]=inf?1.5f:lg(g.hi[i]-y)/8;float ly=lg(y);
  for(int k=0;k<4;k++){D a=v[k];float la=lg(a);f[n++]=sl(y-a)/8;f[n++]=y==a;f[n++]=y<a;f[n++]=a>0&&fmod(y,a)==0;f[n++]=(ly-la)/4;f[n++]=sqr(fabs(y-a));f[n++]=fabs(y-a)<=2;f[n++]=(ly-2*la)/4;f[n++]=sl(y-2*a)/8;f[n++]=sl(2*y-a)/8;}
  for(int a=0;a<4;a++)for(int b=a+1;b<4;b++){D s=v[a]+v[b];f[n++]=sl(y-s)/8;f[n++]=y==s;f[n++]=(ly-lg(v[a])-lg(v[b]))/4;f[n++]=sl(y-fabs(v[a]-v[b]))/8;}
  if(n>NF)abort();}}
// ---- a small set network: shared row layers, mean and max over rows, one hidden layer, one score per step
struct Net{int H1=0,H2=0,H3=0,lin=0;vector<float>w[4],b[4],E;int hist=0;
 bool load(const char*fn){FILE*f=fopen(fn,"rb");if(!f)return false;int h[5];if(fread(h,4,5,f)!=5)return false;H1=h[0];H2=h[1];H3=h[2];lin=h[3];int in[4]={NF,H1,2*H2,H3},out[4]={H1,H2,H3,NA};if(lin){in[0]=2*NF;out[0]=NA;}for(int k=0;k<(lin?1:4);k++){w[k].resize((size_t)in[k]*out[k]);b[k].resize(out[k]);if(fread(w[k].data(),4,w[k].size(),f)!=w[k].size()||fread(b[k].data(),4,out[k],f)!=(size_t)out[k])return false;}if(h[4]){hist=1;E.resize((size_t)6*NA*H3);float z;if(fread(E.data(),4,E.size(),f)!=E.size()||fread(&z,4,1,f)!=1)return false;}fclose(f);return true;}
 static void mv(const vector<float>&W,const vector<float>&B,const float*x,int in,int out,float*y,bool relu){memcpy(y,B.data(),4*out);int nz[1024],n=0;for(int i=0;i<in;i++)if(x[i]!=0)nz[n++]=i;int i=0;const float*w=W.data();
  for(;i+4<=n;i+=4){const float*a=w+(size_t)nz[i]*out,*b=w+(size_t)nz[i+1]*out,*c=w+(size_t)nz[i+2]*out,*d=w+(size_t)nz[i+3]*out;__m256 A=_mm256_set1_ps(x[nz[i]]),B_=_mm256_set1_ps(x[nz[i+1]]),C=_mm256_set1_ps(x[nz[i+2]]),D_=_mm256_set1_ps(x[nz[i+3]]);int j=0;for(;j+8<=out;j+=8){__m256 v=_mm256_loadu_ps(y+j);v=_mm256_fmadd_ps(A,_mm256_loadu_ps(a+j),v);v=_mm256_fmadd_ps(B_,_mm256_loadu_ps(b+j),v);v=_mm256_fmadd_ps(C,_mm256_loadu_ps(c+j),v);v=_mm256_fmadd_ps(D_,_mm256_loadu_ps(d+j),v);_mm256_storeu_ps(y+j,v);}for(;j<out;j++)y[j]+=x[nz[i]]*a[j]+x[nz[i+1]]*b[j]+x[nz[i+2]]*c[j]+x[nz[i+3]]*d[j];}
  for(;i<n;i++){const float*a=w+(size_t)nz[i]*out;__m256 A=_mm256_set1_ps(x[nz[i]]);int j=0;for(;j+8<=out;j+=8)_mm256_storeu_ps(y+j,_mm256_fmadd_ps(A,_mm256_loadu_ps(a+j),_mm256_loadu_ps(y+j)));for(;j<out;j++)y[j]+=x[nz[i]]*a[j];}
  if(relu)for(int j=0;j<out;j++)y[j]=y[j]>0?y[j]:0;}
 void run(const float*F,int m,float*out,const int*hs=nullptr,int nh=0,float*hid=nullptr)const{if(lin){float x[2*NF];for(int k=0;k<NF;k++){float s=0,M=-1e9;for(int i=0;i<m;i++){s+=F[i*NF+k];M=max(M,F[i*NF+k]);}x[k]=s/m;x[NF+k]=M;}mv(w[0],b[0],x,2*NF,NA,out,false);return;}
  float a[512],c[512],p[1024],h[1024];for(int j=0;j<H2;j++){p[j]=0;p[H2+j]=-1e9;}for(int i=0;i<m;i++){mv(w[0],b[0],F+i*NF,NF,H1,a,true);mv(w[1],b[1],a,H1,H2,c,true);for(int j=0;j<H2;j++){p[j]+=c[j]/m;p[H2+j]=max(p[H2+j],c[j]);}}mv(w[2],b[2],p,2*H2,H3,h,false);for(int d=0;d<nh&&d<6;d++){const float*e=&E[((size_t)d*NA+hs[d])*H3];for(int j=0;j<H3;j++)h[j]+=e[j];}for(int j=0;j<H3;j++)h[j]=h[j]>0?h[j]:0;if(hid)memcpy(hid,h,4*H3);mv(w[3],b[3],h,H3,NA,out,false);}};

struct Mac{int ci,j,h[3];};static vector<Mac> MM;
static int cnt(const TP&t,int l){return t->o<0?t->o==l:cnt(t->a,l)+(t->b?cnt(t->b,l):0);}
static bool path(const TP&t,int l){if(t->o==l)return true;if(t->o<0||t->o==MOD)return false;return cnt(t->a,l)?path(t->a,l):t->b&&path(t->b,l);}
static void macros(){MM.clear();for(int c=0;c<(int)CC.size();c++)for(int j=0;j<CC[c].ar;j++){if(cnt(CC[c].t,-5-j)!=1||!path(CC[c].t,-5-j))continue;int n=1;for(int k=1;k<CC[c].ar;k++)n*=4;for(int z=0;z<n;z++){Mac M{c,j,{-1,-1,-1}};int y=z;for(int k=0;k<CC[c].ar;k++)if(k!=j){M.h[k]=y%4;y/=4;}MM.push_back(M);}}}
static bool stepm(const Obs&O,const Goal&g0,const Mac&M,Goal&r){Goal g=g0;const D*q[7];for(int i=0;i<4;i++)q[i]=O.c[i];for(int k=0;k<3;k++)q[4+k]=M.h[k]>=0?O.c[M.h[k]]:O.c[0];TP t=CC[M.ci].t;int l=-5-M.j;while(t->o!=l){if(!t->b){if(!step(O,g,NT_*NQ+t->o,r))return false;t=t->a;}else{bool L=cnt(t->a,l);alignas(64) D w[LM]={0};if(!evc(L?t->b:t->a,q,w,O.m))return false;int ty;switch(t->o){case ADD:ty=T_ADD;break;case SUB:ty=L?T_SUBL:T_SUBR;break;case MUL:ty=T_MUL;break;case DIV:ty=L?T_DIVL:T_DIVR;break;case MAX:ty=T_MAX;break;case MIN:ty=T_MIN;break;default:return false;}if(!stepq(O.m,w,g,ty,r))return false;t=L?t->a:t->b;}for(int i=O.m;i<LM;i++)r.lo[i]=r.hi[i]=0;g=r;}r=g;return true;}
