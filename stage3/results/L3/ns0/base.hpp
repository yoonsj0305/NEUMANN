// structural side of the prototype: exact integer values (doubles below 1e15), forward tables, inverse steps, verification
#include <bits/stdc++.h>
#include <time.h>
using namespace std; typedef double D; const D BIG=1e15; const int LM=16;
enum{INC,DEC,DBL,HALF,SQ,ADD,SUB,MUL,DIV,MOD,MAX,MIN}; static const char*NM[]={"inc","dec","dbl","half","sq","add","sub","mul","div","mod","max","min"};
struct Prob{string g,id;int off,k,shortest,summed;vector<D> v;};
static double cpu(){timespec t;clock_gettime(CLOCK_THREAD_CPUTIME_ID,&t);return t.tv_sec+1e-9*t.tv_nsec;}
static vector<Prob> load(const char*f){ifstream i(f);int n;i>>n;vector<Prob> P(n);for(auto&p:P){i>>p.g>>p.id>>p.off>>p.k>>p.shortest>>p.summed;p.v.resize(30);for(auto&x:p.v)i>>x;}return P;}
struct alignas(64) Vec{D a[LM];};
static inline uint64_t hv(const D*a,int m){uint64_t h=0x9E3779B97F4A7C15ull;for(int i=0;i<m;i++){h^=(uint64_t)(int64_t)a[i];h*=0xff51afd7ed558ccdull;h^=h>>32;}return h;}
static inline bool un(int o,const D*a,D*w,int m){bool ok=true;switch(o){case INC:for(int i=0;i<m;i++)w[i]=a[i]+1;break;case DEC:for(int i=0;i<m;i++)w[i]=a[i]>1?a[i]-1:0;break;case DBL:for(int i=0;i<m;i++)w[i]=2*a[i];break;case HALF:for(int i=0;i<m;i++)w[i]=floor(a[i]*.5);break;default:for(int i=0;i<m;i++)w[i]=a[i]*a[i];}
 D x=0;for(int i=0;i<m;i++)x=x>w[i]?x:w[i];return x<=BIG;}
static inline bool bi(int o,const D*a,const D*b,D*w,int m){D z=1;switch(o){case ADD:for(int i=0;i<m;i++)w[i]=a[i]+b[i];break;case SUB:for(int i=0;i<m;i++)w[i]=a[i]>b[i]?a[i]-b[i]:0;break;case MUL:for(int i=0;i<m;i++)w[i]=a[i]*b[i];break;
 case DIV:for(int i=0;i<m;i++)z=b[i]<z?b[i]:z;if(z<=0)return false;for(int i=0;i<m;i++)w[i]=(D)((int64_t)a[i]/(int64_t)b[i]);break;case MOD:for(int i=0;i<m;i++)z=b[i]<z?b[i]:z;if(z<=0)return false;for(int i=0;i<m;i++)w[i]=(D)((int64_t)a[i]%(int64_t)b[i]);break;
 case MAX:for(int i=0;i<m;i++)w[i]=a[i]>b[i]?a[i]:b[i];break;default:for(int i=0;i<m;i++)w[i]=a[i]<b[i]?a[i]:b[i];}
 if(o==ADD||o==MUL){D x=0;for(int i=0;i<m;i++)x=x>w[i]?x:w[i];return x<=BIG;}return true;}
// open-addressing map from a vector's hash to its index; 64-bit hashes, equality checked by the caller where it matters
struct Map{vector<uint64_t>k;vector<int>v;uint64_t M;int n=0;void init(size_t c){size_t s=64;while(s<c*2)s*=2;k.assign(s,0);v.resize(s);M=s-1;n=0;}inline int get(uint64_t h)const{if(!h)h=1;for(uint64_t i=h&M;;i=(i+1)&M){if(k[i]==h)return v[i];if(!k[i])return -1;}}
 bool put(uint64_t h,int x){if(!h)h=1;uint64_t i=h&M;while(k[i]){if(k[i]==h)return false;i=(i+1)&M;}k[i]=h;v[i]=x;if(++n*2>(int)M){vector<uint64_t>K;vector<int>V;K.swap(k);V.swap(v);k.assign(K.size()*2,0);v.resize(K.size()*2);M=k.size()-1;for(size_t j=0;j<K.size();j++)if(K[j]){uint64_t q=K[j]&M;while(k[q])q=(q+1)&M;k[q]=K[j];v[q]=V[j];}}return true;}};
struct Bank{int m;vector<Vec>v;vector<array<int,3>>d;vector<int8_t>sz;Map H;vector<int>lo;       // d: op, child, child ; leaves op=-1-index
 int add(const D*w,int o,int a,int b,int s){if(!H.put(hv(w,m),v.size()))return -1;Vec x;memset(&x,0,sizeof x);memcpy(x.a,w,m*8);v.push_back(x);d.push_back({o,a,b});sz.push_back(s);return v.size()-1;}
 void grow(int K,double until=1e18){alignas(64) D w[LM];for(int k=lo.size();k<=K;k++){lo.push_back(v.size());int L=lo[k-1],R=lo[k];for(int i=L;i<R;i++)for(int o=0;o<5;o++)if(un(o,v[i].a,w,m))add(w,o,i,-1,k);
   for(int s=0;s<k;s++){int t=k-1-s;int a0=lo[s],a1=lo[s+1],b0=lo[t],b1=lo[t+1];for(int i=a0;i<a1;i++){if((i&63)==0&&cpu()>until){return;}for(int j=b0;j<b1;j++)for(int o=ADD;o<=MIN;o++){if((o==ADD||o==MUL||o==MAX||o==MIN)&&(s>t||(s==t&&j<i)))continue;Vec A=v[i],B=v[j];if(bi(o,A.a,B.a,w,m))add(w,o,i,j,k);}}}}
   }
 int end(int k)const{return k+1<(int)lo.size()?lo[k+1]:v.size();}
 void leaves(const vector<vector<D>>&c,int M){m=M;H.init(1<<12);lo.push_back(0);D w[LM];for(size_t i=0;i<c.size();i++){for(int j=0;j<m;j++)w[j]=c[i][j];add(w,-1-(int)i,-1,-1,0);}}
 string str(int i)const{auto&q=d[i];static const char*L[]={"x","r1","r2","r3"};if(q[0]<0){int l=-1-q[0];return l<4?L[l]:"z"+to_string(l-4);}return q[2]<0?string(NM[q[0]])+"("+str(q[1])+")":string(NM[q[0]])+"("+str(q[1])+","+str(q[2])+")";}};
// a term as a tree, for prediction and size
struct T{int o;shared_ptr<T>a,b;};typedef shared_ptr<T> TP;
static TP tree(const Bank&B,int i){auto&q=B.d[i];auto t=make_shared<T>();t->o=q[0];if(q[0]>=0){t->a=tree(B,q[1]);if(q[2]>=0)t->b=tree(B,q[2]);}return t;}
static TP mk(int o,TP a,TP b=nullptr){auto t=make_shared<T>();t->o=o;t->a=a;t->b=b;return t;}
static int ops(const TP&t){return t->o<0?0:1+ops(t->a)+(t->b?ops(t->b):0);}
static string str(const TP&t){static const char*L[]={"x","r1","r2","r3"};return t->o<0?L[-1-t->o]:t->b?string(NM[t->o])+"("+str(t->a)+","+str(t->b)+")":string(NM[t->o])+"("+str(t->a)+")";}
static bool ev(const TP&t,const D*e,D&r){if(t->o<0){r=e[-1-t->o];return true;}D a,b;if(!ev(t->a,e,a))return false;if(t->b){if(!ev(t->b,e,b))return false;return bi(t->o,&a,&b,&r,1);}return un(t->o,&a,&r,1);}
struct Layer{int n0;vector<D>y;vector<vector<D>>c;int m;};             // y[i] at index n0+i of the shown part ; c: x r1 r2 r3
static bool layer(const Prob&p,int l,Layer&L){vector<D>v(p.v.begin(),p.v.begin()+16);for(int k=0;k<l;k++){for(int i=15;i>k;i--){v[i]-=v[i-1];if(v[i]<0)return false;}}int s=l+3;L.n0=s;L.m=16-s;L.c.assign(4,{});L.y.clear();for(int i=s;i<16;i++){L.y.push_back(v[i]);L.c[0].push_back(p.off+i);for(int k=1;k<4;k++)L.c[k].push_back(v[i-k]);}return true;}
static bool check(const Prob&p,int l,const TP&t){vector<vector<D>>h{vector<D>(p.v.begin(),p.v.begin()+16)};for(int k=0;k<l;k++){auto&q=h.back();vector<D>w(16,0);for(int i=k+1;i<16;i++)w[i]=q[i]-q[i-1];h.push_back(w);}for(int i=16;i<30;i++){D e[4]={(D)p.off+i,h[l][i-1],h[l][i-2],h[l][i-3]},r;if(!ev(t,e,r))return false;h[l].push_back(r);for(int k=l-1;k>=0;k--)h[k].push_back(h[k][i-1]+h[k+1][i]);if(h[0][i]!=p.v[i])return false;}return true;}
