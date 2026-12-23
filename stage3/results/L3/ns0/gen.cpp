// the system's own experience: random terms of its own language, executed, and the steps that undo them. No problem from outside is used
#include "core.hpp"
struct R{uint64_t s;uint64_t n(){s^=s<<13;s^=s>>7;s^=s<<17;return s*0x2545F4914F6CDD1Dull;}int i(int k){return (n()>>33)%k;}double u(){return (n()>>11)*0x1p-53;}};
static TP rt(R&r,int k){if(!k){auto t=make_shared<T>();t->o=-1-r.i(4);return t;}if(r.i(12)<5)return mk(r.i(5),rt(r,k-1));int l=r.i(k);return mk(ADD+r.i(7),rt(r,l),rt(r,k-1-l));}
static bool evr(const TP&t,const Obs&O,D*w){if(t->o<0){memcpy(w,O.c[-1-t->o],8*LM);return true;}alignas(64) D a[LM],b[LM];if(!evr(t->a,O,a))return false;if(t->b)return evr(t->b,O,b)&&bi(t->o,a,b,w,O.m);return un(t->o,a,w,O.m);}
struct Ex{Obs O;Goal g;int lab[24];int nl,left,depth;};
static bool seqof(R&r,const TP&t,int off,D*v,int n){for(int i=0;i<3;i++)v[i]=r.i(8);for(int i=3;i<n;i++){D e[4]={(D)off+i,v[i-1],v[i-2],v[i-3]};if(!ev(t,e,v[i]))return false;}return true;}
template<class E>static void walk(R&r,TP t,Obs&O,int minleft,E emit){Goal g;memset(&g,0,sizeof g);alignas(64) D y[LM]={0};if(!evr(t,O,y))return;for(int i=0;i<O.m;i++)g.lo[i]=g.hi[i]=y[i];
 for(int d=0;;d++){int left=ops(t);if(left<minleft)return;struct C{int a;TP r;};vector<C>c;if(!t->b)c.push_back({NT_*NQ+t->o,t->a});else for(int s=0;s<2;s++){TP q=s?t->a:t->b,o=s?t->b:t->a;if(ops(q)>1)continue;alignas(64) D w[LM]={0};if(!evr(q,O,w))return;int k=-1;for(int j=0;j<NQ;j++)if(O.ok[j]&&!memcmp(w,O.q[j],O.m*8)){k=j;break;}if(k<0)continue;int ty=-1;switch(t->o){case ADD:ty=T_ADD;break;case SUB:ty=s?T_SUBR:T_SUBL;break;case MUL:ty=T_MUL;break;case DIV:ty=s?T_DIVR:T_DIVL;break;case MAX:ty=T_MAX;break;case MIN:ty=T_MIN;break;default:;}if(ty<0)continue;for(int j=k;j<NQ;j++)if(O.ok[j]&&O.same[j]==k)c.push_back({ty*NQ+j,o});}
  if(c.empty())return;Goal n;memset(&n,0,sizeof n);auto&p=c[r.i(c.size())];if(!step(O,g,p.a,n))return;if(!memcmp(&n,&g,sizeof g))return;int id[LM];int e=exact(n,O.m,id);if(e<5)return;emit(g,c.size(),[&](int i){return c[i].a;},left,d);g=n;t=p.r;}}
static vector<Ex>&buf(){static vector<Ex>b;return b;}
extern "C" int gen(uint64_t seed,int n,float*F,float*M,int*L,int*info){R r{seed*0x9E3779B97F4A7C15ull+1};for(int i=0;i<9;i++)r.n();auto&B=buf();size_t need=max(n*4,40000);
 while(B.size()<need){TP t=rt(r,4+r.i(10));D v[30];int off=r.i(3);if(!seqof(r,t,off,v,16))continue;set<D>s(v,v+16);if(s.size()<5)continue;Ex x;memset(&x.O,0,sizeof x.O);int s0=3+(r.i(4)==0);x.O.m=16-s0;for(int i=s0;i<16;i++){x.O.c[0][i-s0]=off+i;for(int k=1;k<4;k++)x.O.c[k][i-s0]=v[i-k];}x.O.fill();
  walk(r,t,x.O,4,[&](const Goal&g,int c,auto lab,int left,int d){Ex y=x;y.g=g;y.nl=min(c,24);for(int i=0;i<y.nl;i++)y.lab[i]=lab(i);y.left=left;y.depth=d;B.push_back(y);});}
 for(int k=0;k<n;k++){size_t j=r.n()%B.size();Ex&x=B[j];memset(F+(size_t)k*13*NF,0,4*13*NF);feats(x.O,x.g,F+(size_t)k*13*NF);for(int i=0;i<13;i++)M[k*13+i]=i<x.O.m;for(int i=0;i<24;i++)L[k*24+i]=i<x.nl?x.lab[i]:-1;info[2*k]=x.left;info[2*k+1]=x.depth;B[j]=B.back();B.pop_back();}
 return 0;}
