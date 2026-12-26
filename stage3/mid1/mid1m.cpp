// MID-1 (contract results/L3/MID1_CONTRACT.md, gate D0 only). g++ -O3 -march=native -std=c++17 mid1.cpp -o mid1 ; ./mid1 <file> <arm> <cpu s per task> [part k of n] [one task]
// State: a table. Rows = the elements of the input (or of a rearrangement by an existing list operation), or the places of the answer, or one row per example.
// Columns are made only with the frozen engine's 12 number operations, reading the same column one row up (u), and reading the first or last row.
// Nothing is named: a position, a count, a running total appear only if they are formed.
// Arms share operations, tables, description length, answer rule. G: demands cut from the answer, inverted, split, met by supplied columns.
// W: whole programs in order of size, no demand (a program with two laws is found only as a pair). C: W, but the cut is given (each law tested alone).
// N: G that may not form any column by reading its own previous row (no positions, counts, totals); everything else kept.
// H: C plus columns and comparisons chosen by a person (position, length, first, last, min, max, sum, =, >). X: G, solved, then the formed columns of its answer are forbidden.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <ctime>
#include <string>
#include <vector>
#include <array>
#include <map>
#include <set>
#include <unordered_map>
#include <algorithm>
#include <functional>
#include <queue>
using namespace std; typedef int I; typedef unsigned long long U; typedef vector<I> V;
const I CAP=1000000, INF=1<<30; enum{INC,DEC,DBL,HALF,SQ,ADD,SUB,MUL,DIV,MOD,MAX,MIN,EQ,GT}; const char*ON[]={"inc","dec","dbl","half","sq","add","sub","mul","div","mod","max","min","eq","gt"};
template<int O> static inline I ap(I a,I b){ if(a<0||b<0)return -1; long long v;
  if(O==INC)v=a+1; else if(O==DEC)v=a?a-1:0; else if(O==DBL)v=2LL*a; else if(O==HALF)v=a/2; else if(O==SQ)v=(long long)a*a; else if(O==ADD)v=(long long)a+b; else if(O==SUB)v=a>b?a-b:0; else if(O==MUL)v=(long long)a*b;
  else if(O==DIV){if(!b)return -1;v=a/b;} else if(O==MOD){if(!b)return -1;v=a%b;} else if(O==MAX)v=max(a,b); else if(O==MIN)v=min(a,b); else if(O==EQ)v=a==b; else v=a>b; return v>CAP?-1:(I)v; }
I apo(int o,I a,I b){ switch(o){
#define Z(O) case O:return ap<O>(a,b);
Z(INC)Z(DEC)Z(DBL)Z(HALF)Z(SQ)Z(ADD)Z(SUB)Z(MUL)Z(DIV)Z(MOD)Z(MAX)Z(MIN)Z(EQ)Z(GT)
#undef Z
} return -1; }
double now(){ timespec t; clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t); return t.tv_sec+t.tv_nsec*1e-9; }
double T0,TL; bool late(){ return now()-T0>TL; } U tests=0;
// ---- arm switches
bool inv_=true,human=false,joint=false,noform=false;
// ---- expressions
struct N{char k;int a,b,o;bool u;}; vector<N> ar; map<array<int,4>,int> ix;
int mk(char k,int a=-1,int b=-1,int o=0){ array<int,4> q{k,a,b,o}; auto it=ix.find(q); if(it!=ix.end())return it->second; bool u=k=='u'; if(k=='1')u=ar[a].u; if(k=='2')u=ar[a].u||ar[b].u; ar.push_back({k,a,b,o,u}); return ix[q]=ar.size()-1; }
struct S{int o,a,b;}; vector<S> sr; // list terms: 0 = the input
const char*LN[]={"xs","rev","sort","tail","init","evens","odds","rotl","rotr","dup","dedup","head","last","cat","il"};
V lap(int o,const V&a,const V&b){ V r; int n=a.size(); switch(o){
 case 1:r=V(a.rbegin(),a.rend());break; case 2:r=a;sort(r.begin(),r.end());break; case 3:if(n)r=V(a.begin()+1,a.end());break; case 4:if(n)r=V(a.begin(),a.end()-1);break;
 case 5:for(int i=0;i<n;i+=2)r.push_back(a[i]);break; case 6:for(int i=1;i<n;i+=2)r.push_back(a[i]);break; case 7:if(n){r=V(a.begin()+1,a.end());r.push_back(a[0]);}break; case 8:if(n){r.push_back(a[n-1]);r.insert(r.end(),a.begin(),a.end()-1);}break;
 case 9:for(I t:a){r.push_back(t);r.push_back(t);}break; case 10:for(I t:a)if(find(r.begin(),r.end(),t)==r.end())r.push_back(t);break; case 11:if(n)r.push_back(a[0]);break; case 12:if(n)r.push_back(a[n-1]);break;
 case 13:r=a;r.insert(r.end(),b.begin(),b.end());break; case 14:{size_t i=0;for(;i<max(a.size(),b.size());i++){if(i<a.size())r.push_back(a[i]);if(i<b.size())r.push_back(b[i]);}}break; } return r; }
V lrun(int s,const V&x){ if(!s)return x; V a=lrun(sr[s].a,x); return sr[s].o>=13?lap(sr[s].o,a,lrun(sr[s].b,x)):lap(sr[s].o,a,a); }
string lsh(int s){ if(!s)return "xs"; return string(LN[sr[s].o])+"("+lsh(sr[s].a)+(sr[s].o>=13?","+lsh(sr[s].b):"")+")"; }
string sh(int e){ N&n=ar[e]; switch(n.k){case'x':return"x";case'u':return"u";case'c':return to_string(n.a);case'1':return string(ON[n.o])+"("+sh(n.a)+")";case'2':return string(ON[n.o])+"("+sh(n.a)+","+sh(n.b)+")";case's':return string("scan")+to_string(n.o)+"["+sh(n.a)+"]";} return string(1,n.k)+(n.b?"@"+lsh(n.b):"")+"<"+sh(n.a)+">"; }
// description length: operations 3.6 bits, leaves 1.5 (constants 4.8), a part used again 3
double lsb(int s){ return s?3.6+lsb(sr[s].a)+(sr[s].o>=13?lsb(sr[s].b):0):0; } double hb(int e);
double dl(int e,set<int>&seen){ N&n=ar[e]; if(n.k=='x'||n.k=='u')return 1.5; if(n.k=='c')return 4.8; if(!seen.insert(e).second)return 3; double h=hb(e); if(h>0)return h; double b=3.6; if(n.k=='s')b=1; if(n.k=='F'||n.k=='L')b+=lsb(n.b); b+=dl(n.a,seen); if(n.k=='2')b+=dl(n.b,seen); return b; }
double dl(int e){ set<int> s; return dl(e,s); }
map<int,double> HB; double hb(int e){ if(!human)return 0; auto i=HB.find(e); return i==HB.end()?0:i->second; }
// running an expression on one input: table = rows of list term q (or nr anonymous rows when q<0)
struct Run{ const V&x; map<int,V> tb; map<array<int,2>,V> m; int nr; Run(const V&x,int nr=0):x(x),nr(nr){}
 const V& rows(int q){ auto i=tb.find(q); if(i!=tb.end())return i->second; return tb[q]=q<0?V(nr,-1):lrun(q,x); }
 I at(int e,int q,int r,I u){ N n=ar[e]; if(n.k=='u')return u; if(!n.u)return col(e,q)[r]; if(n.k=='1')return apo(n.o,at(n.a,q,r,u),0); return apo(n.o,at(n.a,q,r,u),at(n.b,q,r,u)); }
 const V& col(int e,int q){ auto i=m.find({e,q}); if(i!=m.end())return i->second; N n=ar[e]; int R=rows(q).size(); V v(R);
  if(n.k=='x')v=rows(q); else if(n.k=='c')v.assign(R,n.a); else if(n.k=='1'){V a=col(n.a,q);for(int r=0;r<R;r++)v[r]=apo(n.o,a[r],0);} else if(n.k=='2'){V a=col(n.a,q),b=col(n.b,q);for(int r=0;r<R;r++)v[r]=apo(n.o,a[r],b[r]);}
  else if(n.k=='s'){I u=n.o;for(int r=0;r<R;r++)v[r]=u=at(n.a,q,r,u);} else {V a=col(n.a,n.b);I w=a.empty()?(n.k=='L'&&ar[n.a].k=='s'?ar[n.a].o:0):n.k=='F'?a[0]:a.back();v.assign(R,w);}
  return m[{e,q}]=v; } };
// ---- data of one task
vector<V> X,Y; int NE,NS=16;
// ---- pool of supplied columns
struct Imp{int e;V g;int s;}; // one value per example
struct Pool{ int q,R,RS; V of; vector<I*> d; Pool(const Pool&)=delete; ~Pool(){for(I*b:d)free(b);} vector<int> ex; vector<float> bt; vector<int> lv; unordered_map<U,int> seen; map<int,vector<Imp>> imp; bool rowt; size_t cap; set<U> ban;
 int n()const{return ex.size();} const I* c(int i)const{return d[i>>10]+(size_t)(i&1023)*R;}
 U h(const I*v,int m)const{U s=1469598103934665603ULL;for(int r=0;r<m;r++){s=(s^(U)(unsigned)v[r])*0x9E3779B97F4A7C15ULL;s^=s>>29;}return s;}
 int add(const I*v,int e){ return add(v,0,[e]{return e;}); }
 template<class M> int add(const I*v,float eb,M m){ U k=h(v,R); if(!ban.empty()&&ban.count(k))return -1; auto it=seen.find(k); if(it!=seen.end()){if(eb>=bt[it->second]-.01)return -1;int e=m();float b=dl(e);if(b<bt[it->second]-.01){bt[it->second]=b;ex[it->second]=e;}return -1;} if(ex.size()>=cap)return -1; int e=m(); seen.emplace(k,ex.size()); if(!(ex.size()&1023))d.push_back((I*)malloc((size_t)1024*max(R,1)*sizeof(I)));memcpy(d.back()+(ex.size()&1023)*(size_t)R,v,R*sizeof(I)); ex.push_back(e); bt.push_back(dl(e)); return ex.size()-1; }
 // q>=0: rows of a list term on every example (shown ones first); q==-1: places of the shown answers; q==-2: one row per example
 Pool(int q,const vector<V>*ans=0,size_t cap=600000):q(q),rowt(q>=0),cap(cap){ of.push_back(0); for(int e=0;e<NE;e++){int k=q>=0?lrun(q,X[e]).size():q==-1?(e<NS?(*ans)[e].size():0):1;of.push_back(of.back()+k);} R=of[NE];RS=of[NS]; }
 bool okS(const I*v){for(int r=0;r<RS;r++)if(v[r]<0)return false;return true;}
 void scans(int f,int s,vector<I>&t){ // u op f, f op u, both starts
  V fv(c(f),c(f)+R); int fe=ex[f]; if(ar[fe].k=='F'||ar[fe].k=='L')if(s>1)return; for(int o=ADD;o<=MIN;o++)for(int sd=0;sd<2;sd++){if(sd&&(o==ADD||o==MUL||o==MAX||o==MIN))continue;for(int in=0;in<2;in++){
   for(int e=0;e<NE;e++){I u=in;for(int r=of[e];r<of[e+1];r++)t[r]=u=sd?apo(o,fv[r],u):apo(o,u,fv[r]);} if(okS(&t[0]))add(&t[0],bt[f]+6.1f,[&]{int ue=mk('u');return mk('s',sd?mk('2',fe,ue,o):mk('2',ue,fe,o),-1,in);});}}}
 void level(int s,double until){ vector<I> t(R); 
  if(s==0){ if(q>=0){int k=0;for(int e=0;e<NE;e++){V w=lrun(q,X[e]);for(I a:w)t[k++]=a;}add(&t[0],mk('x'));} for(int c=0;c<10;c++){fill(t.begin(),t.end(),c);add(&t[0],mk('c',c));}
   if(human&&q!=-2)for(int z=0;z<2;z++){int e=mk('s',mk('1',mk('u'),-1,INC),-1,0);if(z)e=mk('1',e,-1,DEC);HB[e]=1.5;for(int k=0;k<NE;k++)for(int r=of[k];r<of[k+1];r++)t[r]=r-of[k]+1-z;add(&t[0],e);} }
  for(auto&m:imp[s]){for(int e=0;e<NE;e++)for(int r=of[e];r<of[e+1];r++)t[r]=m.g[e];if(okS(&t[0]))add(&t[0],m.e);}
  if(s){ int a0=lv[s-1],a1=lv[s]; 
   for(int i=a0;i<a1;i++){ V w(c(i),c(i)+R); for(int o=INC;o<=SQ;o++){for(int r=0;r<R;r++)t[r]=apo(o,w[r],0);if(okS(&t[0]))add(&t[0],bt[i]+3.6f,[&]{return mk('1',ex[i],-1,o);});} }
   if(q!=-2&&!noform&&!(human&&s>1)){ if(s==1)for(int o=INC;o<=SQ;o++)for(int in=0;in<2;in++){for(int e=0;e<NE;e++){I u=in;for(int r=of[e];r<of[e+1];r++)t[r]=u=apo(o,u,0);}if(okS(&t[0]))add(&t[0],mk('s',mk('1',mk('u'),-1,o),-1,in));}
    for(int i=a0;i<a1&&now()<until;i++)scans(i,s,t); }
   if(q>=0)for(int i=a0;i<a1;i++){ const char*K="FL"; char ek=ar[ex[i]].k; if(ek=='F'||ek=='L'||ek=='c')continue; for(int z=0;z<2;z++){int e2=mk(K[z],ex[i],q);V w(c(i),c(i)+R);for(int e=0;e<NE;e++)if(of[e]<of[e+1]){I g=z?w[of[e+1]-1]:w[of[e]];for(int r=of[e];r<of[e+1];r++)t[r]=g;}if(okS(&t[0]))add(&t[0],e2);} }
   for(int i=0;i<s;i++){int j=s-1-i; int b0=lv[j],b1=lv[j+1]; for(int a=lv[i];a<lv[i+1];a++){ if(now()>until)break; V w(c(a),c(a)+R); for(int b=b0;b<b1;b++)for(int o=ADD;o<=(human?GT:MIN);o++){ if((o==ADD||o==MUL||o==MAX||o==MIN||o==EQ)&&(i<j||(i==j&&a<=b)))continue; const I*vb=c(b); bool k=true; int r=0;
      #define Z(O) case O:for(;r<R;r++){I v=ap<O>(w[r],vb[r]);if(v<0&&r<RS){k=false;break;}t[r]=v;}break;
      switch(o){Z(ADD)Z(SUB)Z(MUL)Z(DIV)Z(MOD)Z(MAX)Z(MIN)Z(EQ)Z(GT)}
      #undef Z
      if(k)add(&t[0],bt[a]+bt[b]+3.6f-(a==b?bt[b]:0),[&]{return mk('2',ex[a],ex[b],o);}); } } } }
  if(lv.empty())lv.push_back(0); lv.push_back(n()); }
 void upto(int s,double until){ while((int)lv.size()-2<s)level(lv.empty()?0:lv.size()-1,until); }
};
// ---- demands
struct D{V lo,hi;}; struct Sol{double b;int e;}; struct Sols{vector<Sol> v; U rank=0; set<int> dead; void put(int e){if(dead.count(e))return;double b=dl(e);for(auto&s:v)if(s.e==e)return;v.push_back({b,e});} double best()const{double m=1e9;for(auto&s:v)m=min(m,s.b);return m;} };
double simp(const D&d){ map<I,int> f;int n=0;for(size_t r=0;r<d.lo.size();r++){if(d.lo[r]<=0&&d.hi[r]>=INF)continue;I k=d.lo[r]==d.hi[r]?d.lo[r]:d.lo[r]==1&&d.hi[r]>=INF?-7:-10-d.lo[r];f[k]++;n++;}double s=0;for(auto&p:f)s+=p.second*log2((double)n/p.second)+(p.first>1?2*log2(p.first+1.)+1:2);return s; }
double evid(const D&d){ int n=0,z=0,p=0;I mx=0;bool bl=true;for(size_t r=0;r<d.lo.size();r++){if(d.lo[r]<=0&&d.hi[r]>=INF)continue;n++;if(d.hi[r]==0)z++;else p++;if(d.hi[r]<INF)mx=max(mx,d.hi[r]);if(d.hi[r]!=0&&!(d.lo[r]==1&&d.hi[r]>=INF))bl=false;} if(!n)return 0; if(bl)return (z?z*log2((double)n/z):0)+(p?p*log2((double)n/p):0); return n*log2(mx+2.); }
bool fits(const D&d,const I*v){ tests++; int n=d.lo.size();for(int r=0;r<n;r++)if(v[r]<d.lo[r]||v[r]>d.hi[r])return false;return true; }
// what must stand at v so that o(v,a) (side 0) or o(a,v) (side 1) meets the demand; false = impossible or not an interval
bool back(const D&d,int o,int sd,const I*a,D&w){ int n=d.lo.size();w.lo.resize(n);w.hi.resize(n);bool any=false; for(int r=0;r<n;r++){ long long l=d.lo[r],h=d.hi[r],p,q,c=a?a[r]:0; bool f=h>=INF; if(l<=0&&f){w.lo[r]=0;w.hi[r]=INF;continue;}
  switch(o){ case INC:p=l-1;q=h-1;break; case DEC:p=l?l+1:0;q=h+1;break; case DBL:p=(l+1)/2;q=h/2;break; case HALF:p=2*l;q=2*h+1;break; case SQ:p=(long long)ceil(sqrt((double)l)-1e-9);q=(long long)floor(sqrt((double)h)+1e-9);break;
   case ADD:p=l-c;q=h-c;break; case SUB:if(!sd){p=l?l+c:0;q=h+c;}else{if(c<l)return false;p=c-h;q=l?c-l:INF;if(p<0)p=0;if(f)p=0;w.lo[r]=p;w.hi[r]=min<long long>(q,INF);if(w.lo[r]>0||w.hi[r]<INF)any=true;continue;}break;
   case MUL:if(!c){if(l>0)return false;p=0;q=INF;w.lo[r]=0;w.hi[r]=INF;continue;}p=(l+c-1)/c;q=h/c;break; case DIV:if(sd||!c)return false;p=l*c;q=(h+1)*c-1;break;
   case MIN:if(c<l)return false;p=l;q=c<=h?INF:h;if(c<=h)f=true;break; case MAX:if(c>h)return false;q=h;p=c>=l?0:l;break; default:return false;}
  if(p<0)p=0; if(f)q=INF; if(q>=INF)q=INF; if(q<p)return false; w.lo[r]=p;w.hi[r]=q; if(p>0||q<INF)any=true; } return any; }
bool exact(const D&d){for(size_t r=0;r<d.lo.size();r++)if(d.lo[r]!=d.hi[r])return false;return true;}
bool boolish(const D&d){for(size_t r=0;r<d.lo.size();r++)if(!(d.hi[r]==0||(d.lo[r]<=1&&d.hi[r]>=INF)))return false;return true;}
typedef function<int(int)> Wrap;
void close(Pool&P,const D&d,int from,int to,const Wrap&w,Sols&s){ for(int i=from;i<to;i++)if(fits(d,P.c(i)))s.put(w(P.ex[i])); }
// all pairs of supplied columns from two size levels, tested against a demand
template<class G> void pairs(Pool&P,int i,int j,const D&d,double until,G hit){ int n=d.lo.size(); for(int a=P.lv[i];a<P.lv[i+1];a++){ if(now()>until)return; const I*va=P.c(a); for(int b=P.lv[j];b<P.lv[j+1];b++){const I*vb=P.c(b);
  for(int o=ADD;o<=(human?GT:MIN);o++){ if((o==ADD||o==MUL||o==MAX||o==MIN||o==EQ)&&i<j)continue; int r=0;
   #define Z(O) case O:for(;r<n;r++){I v=ap<O>(va[r],vb[r]);if(v<d.lo[r]||v>d.hi[r])break;}break;
   switch(o){Z(ADD)Z(SUB)Z(MUL)Z(DIV)Z(MOD)Z(MAX)Z(MIN)Z(EQ)Z(GT)}
   #undef Z
   tests++; if(r==n)hit(o,a,b); } } } }
// a yes/no demand is split: every part must hold where all must hold, and the parts together cover the rest
typedef array<U,8> B8;
void split(Pool&P,const D&d,double until,const Wrap&w,Sols&s,int deep,bool stream){ int n=d.lo.size(); if(n>512)return; V z,p; for(int r=0;r<n;r++){if(d.hi[r]==0)z.push_back(r);else if(d.lo[r]==1)p.push_back(r);} if(z.empty()||p.empty())return;
 for(int form=0;form<2;form++){ // 0: min(a,b), each nonzero on p, one of them zero on every z   1: add(a,b), each zero on z, one nonzero on every p
  V&must=form?z:p,&cov=form?p:z; map<B8,pair<float,int>> pat; map<B8,array<int,3>> how; B8 full{};for(size_t k=0;k<cov.size();k++)full[k>>6]|=1ULL<<(k&63);
  auto put=[&](function<I(int)> v,double b,int e,array<int,3> t){ B8 m{};bool any=false;for(size_t k=0;k<cov.size();k++){I x=v(cov[k]);if(x<0)return;if((x!=0)==(form==1)){m[k>>6]|=1ULL<<(k&63);any=true;}} if(!any)return; auto it=pat.find(m);if(it==pat.end()||b<it->second.first){pat[m]={(float)b,e};how[m]=t;} };
  for(int i=0;i<P.n();i++){ const I*v=P.c(i); tests++; bool k=true;for(int r:must)if((v[r]!=0)==(form==1)||v[r]<0){k=false;break;} if(k)put([&](int r){return v[r];},P.bt[i],P.ex[i],{-1,0,0}); }
  if(stream&&P.lv.size()>3)for(int sw=0;sw<2;sw++){int i=sw?1:2,j=sw?2:1; for(int a=P.lv[i];a<P.lv[i+1]&&now()<until;a++){const I*va=P.c(a);for(int b=P.lv[j];b<P.lv[j+1];b++){const I*vb=P.c(b);for(int o:{SUB,ADD,MOD,MIN,MAX}){ if(o!=SUB&&o!=MOD&&sw)continue; tests++; bool k=true;for(int r:must){I x=apo(o,va[r],vb[r]);if(x<0||(x!=0)==(form==1)){k=false;break;}} if(k)put([&](int r){return apo(o,va[r],vb[r]);},P.bt[a]+P.bt[b]+3.6,-1,{o,P.ex[a],P.ex[b]}); }}}}
  vector<tuple<float,B8,int>> L; for(auto&q:pat)L.push_back({q.second.first,q.first,q.second.second}); sort(L.begin(),L.end(),[](auto&a,auto&b){return get<0>(a)<get<0>(b);}); if(L.size()>30000)L.resize(30000);
  auto E=[&](int i){int e=get<2>(L[i]);if(e>=0)return e;auto h=how[get<1>(L[i])];return mk('2',h[1],h[2],h[0]);};
  double best=1e9;int found=0; for(size_t i=0;i<L.size()&&now()<until;i++){ if(get<0>(L[i])*2>best+8)break; const B8&a=get<1>(L[i]); for(size_t j=i;j<L.size();j++){ double c=get<0>(L[i])+get<0>(L[j]); if(c>best+8)break; const B8&b=get<1>(L[j]);tests++;bool k=true;for(int q=0;q<8;q++)if((a[q]|b[q])!=full[q]){k=false;break;} if(k){best=min(best,c);if(found++<60)s.put(w(i==j?E(i):mk('2',E(i),E(j),form?ADD:MIN)));} } }
  if(deep&&s.v.empty()){ // three parts: fix one that covers much, the rest is a smaller demand
   vector<pair<double,int>> g;for(size_t i=0;i<L.size();i++){int c=0;for(U q:get<1>(L[i]))c+=__builtin_popcountll(q);g.push_back({get<0>(L[i])-c*(double)60/cov.size(),i});}sort(g.begin(),g.end());
   for(size_t t=0;t<g.size()&&t<6&&now()<until;t++){int i=g[t].second;D q=d;for(size_t k=0;k<cov.size();k++)if(get<1>(L[i])[k>>6]>>(k&63)&1){q.lo[cov[k]]=0;q.hi[cov[k]]=INF;}int e=E(i);split(P,q,until,[&](int f){return w(mk('2',e,f,form?ADD:MIN));},s,0,false);} } } }
struct Qn{double f,g;D d;Wrap w;int dep;bool operator<(const Qn&o)const{return f>o.f;}};
void rowsplit(Pool&P,const D&d,const function<void(int,int,D,double)>&hit){ int n=d.lo.size();if(n>512||!exact(d))return; struct A{float b;int i;B8 m;int c;};vector<A> L;set<B8> sn; vector<pair<float,int>> o;for(int i=0;i<P.lv[2];i++)o.push_back({P.bt[i],i});sort(o.begin(),o.end());
 for(auto&z:o){const I*v=P.c(z.second);B8 m{};int c=0;for(int r=0;r<n;r++)if(v[r]==d.lo[r])m[r>>6]|=1ULL<<(r&63),c++;tests++;if(c&&c<n&&sn.insert(m).second)L.push_back({z.first,z.second,m,c});}
 vector<tuple<float,int,int>> g;for(size_t i=0;i<L.size();i++)for(size_t j=0;j<L.size();j++)if(i!=j&&L[i].c>=L[j].c&&L[i].c+L[j].c>=n){int u=0;for(int q=0;q<8;q++)u+=__builtin_popcountll(L[i].m[q]|L[j].m[q]);if(u==n)g.push_back({L[i].b+L[j].b,i,j});} sort(g.begin(),g.end());
 for(size_t t=0;t<g.size()&&t<6;t++){A&a=L[get<1>(g[t])],&b=L[get<2>(g[t])];D z;z.lo.assign(n,0);z.hi.assign(n,INF);for(int r=0;r<n;r++){bool x=a.m[r>>6]>>(r&63)&1,y=b.m[r>>6]>>(r&63)&1;if(x&&!y)z.hi[r]=0;else if(y&&!x)z.lo[r]=1;}hit(P.ex[a.i],P.ex[b.i],z,a.b+b.b);} }
void need(Pool&P,const D&d0,double until,Sols&s,int eff){ // demand -> supply
 int one=mk('c',1); auto flip=[&](const D&d){D f=d;for(size_t r=0;r<d.lo.size();r++){if(d.hi[r]==0){f.lo[r]=1;f.hi[r]=INF;}else if(d.lo[r]>=1){f.lo[r]=f.hi[r]=0;}}return f;};
 Wrap id=[](int e){return e;}; close(P,d0,0,P.n(),id,s); if(eff<2)return;
 priority_queue<Qn> Q; Q.push({simp(d0),0,d0,id,0}); unordered_map<U,int> hs; for(int i=0;i<P.n();i++)hs.emplace(P.h(P.c(i),P.RS),i); set<U> done; int pops=0; double tb=s.best();
 vector<Qn> nxs; while(!Q.empty()&&now()<until&&pops<4000){ Qn q=Q.top();Q.pop(); if(q.g>min(tb,s.best())+3)continue; U k=0;for(size_t r=0;r<q.d.lo.size();r++)k=(k^(U)q.d.lo[r]*31^(U)q.d.hi[r])*0x9E3779B97F4A7C15ULL,k^=k>>31; if(!done.insert(k).second)continue; pops++;
  if(q.dep)close(P,q.d,0,P.n(),q.w,s);
  if(boolish(q.d)){ D f=flip(q.d);Wrap wf=[q,one](int e){return q.w(mk('2',one,e,SUB));}; close(P,f,0,P.n(),wf,s); bool st=eff>3&&(q.dep<2||q.dep==7); split(P,q.d,until,q.w,s,st,st); split(P,f,until,wf,s,st,st); if(q.dep==0)continue; continue; }
  if(q.dep<2&&eff>1)rowsplit(P,q.d,[&](int a,int b,D z,double g){ nxs.push_back({q.g+g+18+simp(z),q.g+g+18,z,[q,a,b,one](int e){int k=mk('2',one,e,SUB),j=mk('2',one,k,SUB);return q.w(mk('2',mk('2',a,k,MUL),mk('2',b,j,MUL),ADD));},7}); });
  for(auto&t:nxs)Q.push(t);nxs.clear();
  bool ex=exact(q.d); D w; int lim=P.q==-2&&ex?P.n():P.lv.size()>3&&ex?P.lv[3]:P.lv[2]; vector<Qn> nx; double here=simp(q.d);
  for(int o=INC;o<=SQ;o++)if(back(q.d,o,0,0,w)){double v=simp(w);nx.push_back({q.g+3.6+v,q.g+3.6,w,[q,o](int e){return q.w(mk('1',e,-1,o));},q.dep+1});}
  for(int i=0;i<lim&&now()<until;i++){ const I*a=P.c(i); int ae=P.ex[i]; for(int o=ADD;o<=MIN;o++)for(int sd=0;sd<(o==SUB?2:1);sd++){ tests++; if(!back(q.d,o,sd,a,w))continue; Wrap wr=[q,ae,o,sd](int e){return q.w(sd?mk('2',ae,e,o):mk('2',e,ae,o));}; 
    if(exact(w)){auto it=hs.find(P.h(&w.lo[0],P.RS));if(it!=hs.end()&&fits(w,P.c(it->second)))s.put(wr(P.ex[it->second]));}
    double v=simp(w); if(v<here-3)nx.push_back({q.g+P.bt[i]+3.6+v,q.g+P.bt[i]+3.6,w,wr,q.dep+1}); } }
  if(eff>2||q.dep==0){ size_t m=min<size_t>(nx.size(),eff>2?60:8); partial_sort(nx.begin(),nx.begin()+m,nx.end(),[](const Qn&a,const Qn&b){return a.f<b.f;}); for(size_t t=0;t<m;t++)if(nx[t].dep<=4)Q.push(nx[t]); } } }
void rowsplit(Pool&P,const D&d,const function<void(int,int,D,double)>&hit);
void forward(Pool&P,const D&d,int s,double until,Sols&S){
 if(human&&s==2&&exact(d)){int one=mk('c',1);rowsplit(P,d,[&](int a,int b,D z,double){close(P,z,0,P.lv[3],[&](int e){int k=mk('2',one,e,SUB),j=mk('2',one,k,SUB);return mk('2',mk('2',a,k,MUL),mk('2',b,j,MUL),ADD);},S);});} // supply only: every column of size s, tested against the demand
 if(s<=3){ if(s+1<(int)P.lv.size()){U b=tests;close(P,d,P.lv[s],P.lv[s+1],[](int e){return e;},S);if(!S.v.empty()&&!S.rank)S.rank=tests-b;} return; }
 for(int i=0;i<s;i++){int j=s-1-i;if(i>3||j>3)continue; pairs(P,i,j,d,until,[&](int o,int a,int b){ if(S.v.size()<100)S.put(mk('2',P.ex[a],P.ex[b],o)); });} }
// ---- how an answer is put together
struct Part{char k;int q;int w;int c;vector<int> dem;}; // K keep rows of q with value w | M c values per row | A places of the answer | S one value | Q the whole list q
struct Dem{int tab;int fr;D d;vector<V> ans;Sols s;double ev;}; struct Frame{vector<Part> p;vector<Dem> d;double b;};
vector<int> srcs; vector<Imp> glob; map<int,Pool*> PL;
vector<Frame> frames;
void imports(Pool&P,int q){ for(auto&m:glob){ if(q>=0&&ar[m.e].b==q)continue; P.imp[m.s].push_back(m); } }
bool sub(const vector<V>&W,const vector<V>&ys,D&d){ d.lo.clear();d.hi.clear();int kept=0,drop=0; for(int e=0;e<NS;e++){const V&w=W[e],&y=ys[e];int n=w.size(),m=y.size();if(m>n)return false; V f(n+1),g(n+1);for(int i=0;i<n;i++)f[i+1]=f[i]+(f[i]<m&&w[i]==y[f[i]]);if(f[n]<m)return false; g[n]=0;for(int i=n-1;i>=0;i--)g[i]=g[i+1]+(g[i+1]<m&&w[i]==y[m-1-g[i+1]]);
  for(int i=0;i<n;i++){bool dr=f[i]+g[i+1]>=m,kp=false;for(int t=max(0,m-1-g[i+1]);t<=min(f[i],m-1);t++)if(y[t]==w[i])kp=true;if(!kp&&!dr)return false;if(kp&&dr){d.lo.push_back(0);d.hi.push_back(INF);}else if(kp){d.lo.push_back(1);d.hi.push_back(INF);kept++;}else{d.lo.push_back(0);d.hi.push_back(0);drop++;}} } return kept&&drop; }
Pool* pool(int q){ auto i=PL.find(q); if(i!=PL.end())return i->second; Pool*p=new Pool(q); imports(*p,q); return PL[q]=p; }
set<string> fseen;
void cut(vector<V> ys,vector<Part> pre,vector<Part> suf,vector<Dem> dm,double b,int dep){ bool emp=true;for(auto&y:ys)if(!y.empty())emp=false; auto done=[&](Part c,vector<Dem> x,double bb){Frame f;f.p=pre;vector<Dem> all=dm;for(auto&t:x){c.dem.push_back(all.size());all.push_back(t);}f.p.push_back(c);for(auto&t:suf)f.p.push_back(t);f.d=all;f.b=b+bb;frames.push_back(f);};
 if(emp&&dep)return;
 for(int q:srcs){ vector<V> W(NE);bool all=true;for(int e=0;e<NE;e++){W[e]=lrun(q,X[e]);if(e<NS&&W[e]!=ys[e])all=false;} if(all){done({'Q',q,-1,0,{}},{},lsb(q));if(!dep)return;continue;}
  int mult=0;bool ok=true;for(int e=0;e<NS;e++){int n=W[e].size(),m=ys[e].size();if(!n){if(m)ok=false;continue;}if(m%n||!m||(mult&&m/n!=mult)){ok=false;break;}mult=m/n;}
  if(ok&&mult&&mult<=3){vector<Dem> x;for(int c=0;c<mult;c++){Dem t;t.tab=q;for(int e=0;e<NS;e++)for(size_t i=0;i<W[e].size();i++)t.d.lo.push_back(ys[e][i*mult+c]);t.d.hi=t.d.lo;x.push_back(t);}done({'M',q,-1,mult,{}},x,lsb(q)+2);}
  if(!dep||lsb(q)<4){ Pool*P=pool(q);P->upto(q==0?2:lsb(q)<4?1:0,1e18); int nw=0; vector<pair<float,int>> o;for(int i=0;i<P->n();i++)o.push_back({P->bt[i],i});sort(o.begin(),o.end()); for(auto&z:o){ if(nw>=(q==0?4:1))break;const I*v=P->c(z.second);bool var=false;for(int e=0;e<NE&&!var;e++)for(int r=P->of[e]+1;r<P->of[e+1];r++)if(v[r]!=v[r-1]){var=true;break;}if(!var)continue; vector<V> w(NS);for(int e=0;e<NS;e++)w[e]=V(v+P->of[e],v+P->of[e+1]);D d;if(!sub(w,ys,d))continue;Dem t;t.tab=q;t.d=d;done({'K',q,P->ex[z.second],0,{}},{t},lsb(q)+z.first);nw++;} } }
 { Dem l,v;l.tab=-2;v.tab=-1;v.ans=ys;int tot=0;for(int e=0;e<NS;e++){l.d.lo.push_back(ys[e].size());for(I a:ys[e])v.d.lo.push_back(a);tot+=ys[e].size();}l.d.hi=l.d.lo;v.d.hi=v.d.lo; bool one=true;for(int e=0;e<NS;e++)if(ys[e].size()!=1)one=false; if(one){Dem g;g.tab=-2;g.d=v.d;done({'S',-1,-1,0,{}},{g},0);}else if(tot)done({'A',-1,-1,0,{}},{l,v},3); }
 if(dep>=2)return; bool ne=true,two=false;for(auto&y:ys){if(y.empty())ne=false;if(y.size()>1)two=true;}
 for(int q:srcs){ if(lsb(q)>4)continue; for(int sd=0;sd<2;sd++){ bool k=true,some=false;vector<V> z(NS);for(int e=0;e<NS&&k;e++){V w=lrun(q,X[e]);const V&y=ys[e];if(w.size()>y.size()||!equal(w.begin(),w.end(),sd?y.end()-w.size():y.begin())){k=false;break;}if(!w.empty())some=true;z[e]=sd?V(y.begin(),y.end()-w.size()):V(y.begin()+w.size(),y.end());} if(!k||!some||z==ys)continue; Part p{'Q',q,-1,0,{}}; if(sd){auto s2=suf;s2.insert(s2.begin(),p);cut(z,pre,s2,dm,b+lsb(q)+2,dep+1);}else{auto p2=pre;p2.push_back(p);cut(z,p2,suf,dm,b+lsb(q)+2,dep+1);} } }
 if(ne&&two)for(int sd=0;sd<2;sd++){Dem g;g.tab=-2;vector<V> z(NS);for(int e=0;e<NS;e++){const V&y=ys[e];g.d.lo.push_back(sd?y.back():y[0]);z[e]=sd?V(y.begin(),y.end()-1):V(y.begin()+1,y.end());}g.d.hi=g.d.lo;Part p{'S',-1,-1,0,{(int)dm.size()}};auto d2=dm;d2.push_back(g);if(sd){auto s2=suf;s2.insert(s2.begin(),p);cut(z,pre,s2,d2,b+2,dep+1);}else{auto p2=pre;p2.push_back(p);cut(z,p2,suf,d2,b+2,dep+1);}} }
bool play(const Frame&f,const vector<int>&law,const V&x,V&out){ out.clear(); for(auto&p:f.p){ Run r(x); if(p.k=='Q'){V w=lrun(p.q,x);out.insert(out.end(),w.begin(),w.end());} else if(p.k=='S'){Run g(x,1);I v=g.col(law[p.dem[0]],-2)[0];if(v<0)return false;out.push_back(v);}
  else if(p.k=='K'){V w=r.col(p.w,p.q),k=r.col(law[p.dem[0]],p.q);for(size_t i=0;i<w.size();i++){if(k[i]<0||w[i]<0)return false;if(k[i])out.push_back(w[i]);}} else if(p.k=='M'){vector<V> c;for(int j:p.dem)c.push_back(r.col(law[j],p.q));for(size_t i=0;i<c[0].size();i++)for(auto&v:c){if(v[i]<0)return false;out.push_back(v[i]);}}
  else {Run g(x,1);I n=g.col(law[p.dem[0]],-2)[0];if(n<0||n>300)return false;Run a(x,n);V v=a.col(law[p.dem[1]],-1);for(I t:v){if(t<0)return false;out.push_back(t);}} } return true; }
string fsh(const Frame&f,const vector<int>&law){ string s;for(auto&p:f.p){if(!s.empty())s+=" ++ ";if(p.k=='Q')s+=lsh(p.q);else if(p.k=='K')s+="keep "+lsh(p.q)+(ar[p.w].k=='x'?"":" value "+sh(p.w))+" where "+sh(law[p.dem[0]]);else if(p.k=='S')s+="["+sh(law[p.dem[0]])+"]";else if(p.k=='M'){s+="each of "+lsh(p.q)+" ->";for(int j:p.dem)s+=" "+sh(law[j]);}else s+="answer of length "+sh(law[p.dem[0]])+" at each place "+sh(law[p.dem[1]]);}return s; }
void formed(int e,set<int>&o){ N&n=ar[e]; if(n.k=='s')o.insert(e); if(n.a>=0&&n.k!='c'&&n.k!='x'&&n.k!='u')formed(n.a,o); if(n.k=='2')formed(n.b,o); }
set<int> banned; // formed columns forbidden (arm X)
void banIn(Pool&P){ for(int e:banned){ vector<I> t; for(int k=0;k<NE;k++){ if(P.q==-1){V l;if(k<NS)l=V(P.of[k+1]-P.of[k],-1);Run r(X[k],l.size());V v=r.col(e,-1);t.insert(t.end(),v.begin(),v.end());}else if(P.q>=0){Run r(X[k]);V v=r.col(e,P.q);t.insert(t.end(),v.begin(),v.end());} } if((int)t.size()==P.R)P.ban.insert(P.h(&t[0],P.R)); } }
struct Out{double joint;int verdict;string s;double b,cpu;U tests;Frame f;vector<int> law;int nforms;};
Out solve(){ // verdict 1 right 0 wrong -1 silent (no law) -2 silent (rule)
 T0=now();tests=0;for(auto&p:PL)delete p.second;PL.clear();frames.clear();glob.clear(); Out R{0,-1,"",0,0,0,{}, {},0};
 // small globals: first element of each one-step rearrangement; first and last of the smallest formed columns of the input itself
 { set<V> sv; auto g=[&](int e,int s){V v(NE);bool ok=true;for(int k=0;k<NE;k++){Run r(X[k],1);v[k]=r.col(e,-2)[0];if(k<NS&&v[k]<0)ok=false;}if(ok&&sv.insert(v).second)glob.push_back({e,v,s});};
   Pool*P=new Pool(0);if(!banned.empty())banIn(*P);P->upto(1,1e18);PL[0]=P; int x=mk('x'); for(int q:srcs)if(lsb(q)<4)g(mk('F',x,q),1+(q!=0)); 
   if(human){int i=mk('s',mk('1',mk('u'),-1,INC),-1,0);int n=mk('L',i,0);HB[i]=1.5;HB[n]=1.5;g(n,0);int f=mk('F',x,0),l=mk('L',x,0),lo=0,hi=0,sum=mk('L',mk('s',mk('2',mk('u'),x,ADD),-1,0),0);for(int q:srcs){if(sr[q].o==2&&sr[q].a==0&&q)lo=mk('F',x,q),hi=mk('L',x,q);}for(int e:{f,l,lo,hi,sum}){HB[e]=1.5;g(e,0);}for(auto&m:glob)if(HB.count(m.e))m.s=0;}
   for(int i=P->lv[1];i<P->lv[2];i++){int e=P->ex[i];if(ar[e].k=='s'){g(mk('L',e,0),2);g(mk('F',e,0),2);}else if(ar[e].k=='L'||ar[e].k=='F')g(e,1);} for(int q:srcs)if(q&&sr[q].o==10&&sr[q].a==0){int i=mk('s',mk('1',mk('u'),-1,INC),-1,0);if(!banned.count(i)&&!noform)g(mk('L',i,q),3);} 
   delete P;PL.clear(); }
 vector<V> ys(Y.begin(),Y.begin()+NS); 
 auto prep=[&](Pool*P){ if(!banned.empty())banIn(*P); if(human&&P->q!=-2){int i=mk('s',mk('1',mk('u'),-1,INC),-1,0);P->imp[0];(void)i;} };
 for(int q:srcs){Pool*P=pool(q);prep(P);} 
 cut(ys,{},{},{},0,0);
 for(auto&f:frames)for(auto&d:f.d)d.ev=evid(d.d);
 auto est=[&](const Frame&f){double s=f.b;for(auto&d:f.d)s+=min(simp(d.d),200.)*.3+3;return s;}; stable_sort(frames.begin(),frames.end(),[&](const Frame&a,const Frame&b){return est(a)<est(b);}); if(frames.size()>40)frames.resize(40); R.nforms=frames.size();
 map<string,Sols*> memo; auto key=[&](const Dem&d){string k=to_string(d.tab)+":";k.append((const char*)&d.d.lo[0],d.d.lo.size()*4);k.append((const char*)&d.d.hi[0],d.d.hi.size()*4);if(d.tab==-1)for(auto&a:d.ans)k+=","+to_string(a.size());return k;};
 for(auto&f:frames)for(auto&d:f.d){auto k=key(d);if(!memo.count(k))memo[k]=new Sols;}
 map<string,Pool*> AP; Pool*GP=0; auto place=[&](Dem&d,int eff,int top=9)->Pool*{ Pool*P; if(d.tab>=0){bool nw=!PL.count(d.tab);P=pool(d.tab);if(nw)prep(P);} else if(d.tab==-1){string k;for(auto&a:d.ans)k+=","+to_string(a.size());auto i=AP.find(k);if(i==AP.end()){P=new Pool(-1,&d.ans);imports(*P,-1);prep(P);AP[k]=P;}else P=i->second;}
   else { int want=eff; if(!GP||(eff>=2&&GP->cap==1)){ } P=GP; if(!P||P->cap==(size_t)(eff>=2?0:-1)){} static int lvl; if(!GP||lvl<(want>2?3:min(top+1,2))){ delete GP; GP=new Pool(-2,0,400000); lvl=want>2?3:min(top+1,2); imports(*GP,-2); bool nw=!PL.count(0); Pool*B=pool(0); if(nw)prep(B); B->upto(want>2?3:min(top+1,2),T0+TL*.5); set<V> sv; 
       auto agg=[&](int i,int sz,bool sc){ V v(NE); int e=B->ex[i]; const I*c=B->c(i); if(sc)for(int o:{ADD,MUL,MAX}){ int in=o==MUL; bool ok=true; for(int k=0;k<NE;k++){I u=in;for(int r=B->of[k];r<B->of[k+1];r++)u=apo(o,u,c[r]);v[k]=u;if(k<NS&&u<0)ok=false;} if(ok&&sv.insert(v).second)GP->imp[sz].push_back({mk('L',mk('s',mk('2',mk('u'),e,o),-1,in),0),v,sz}); } };
       if(banned.empty()&&!noform)for(int s=0;s<(int)B->lv.size()-1;s++)for(int i=B->lv[s];i<B->lv[s+1];i++)agg(i,s+2,true); } P=GP; }
   { size_t tot=0; auto sz=[](Pool*p){return (size_t)p->n()*p->R*sizeof(I)+p->ex.size()*70;}; for(auto&p:PL)tot+=sz(p.second);for(auto&p:AP)tot+=sz(p.second); // big tables not in use are dropped and rebuilt when needed
     if(tot>(size_t)900<<20){ for(auto i=PL.begin();i!=PL.end();)if(i->second!=P&&i->second->n()>20000){delete i->second;i=PL.erase(i);}else ++i; for(auto i=AP.begin();i!=AP.end();)if(i->second!=P&&i->second->n()>20000){delete i->second;i=AP.erase(i);}else ++i; } }
   P->upto(min(top,eff>=3?3:2),T0+TL); return P; };
 auto finish=[&](bool any){ // the shortest whole program; equal length and different predictions, or a law not shorter than its evidence -> silent
   for(;;){ double bb=1e9;const Frame*bf=0; for(auto&f:frames){double s=f.b;bool k=true;for(auto&d:f.d){double m=memo[key(d)]->best();if(m>1e8){k=false;break;}s+=m;}if(k&&s<bb){bb=s;bf=&f;}} if(!bf)return false;
   vector<vector<V>> pr; string first; bool weak=false; for(auto&f:frames){ double s=f.b;bool k=true;vector<vector<int>> alt;for(auto&d:f.d){Sols*o=memo[key(d)];double m=o->best();if(m>1e8){k=false;break;}s+=m;vector<int> a;for(auto&t:o->v)if(t.b<m+.01&&a.size()<12)a.push_back(t.e);alt.push_back(a);} if(!k||s>bb+.01)continue;
     vector<int> id(alt.size(),0); for(int guard=0;guard<150;guard++){ vector<int> law;for(size_t i=0;i<alt.size();i++)law.push_back(alt[i][id[i]]); vector<V> p;bool good=true;for(int e=0;e<NE;e++){V o;bool g=play(f,law,X[e],o);if(e<NS&&(!g||o!=Y[e]))good=false;if(e>=NS)p.push_back(g?o:V{-1});} if(good){ if(pr.empty()){R.s=fsh(f,law);R.f=f;R.law=law;R.b=bb;R.joint=1;for(auto&d:f.d)R.joint*=max<double>(1,memo[key(d)]->rank);for(size_t i=0;i<f.d.size();i++)if(dl(law[i])>=f.d[i].ev&&dl(law[i])>9)weak=true;} pr.push_back(p);} size_t i=0;while(i<id.size()&&++id[i]==(int)alt[i].size())id[i++]=0;if(i==id.size())break; } }
   if(pr.empty()){ bool cutout=false; for(auto&f:frames){double s=f.b;bool k=true;for(auto&d:f.d){double m=memo[key(d)]->best();if(m>1e8){k=false;break;}s+=m;}if(!k||s>bb+.01)continue; Dem*w=0;for(auto&d:f.d)if(!w||d.tab>=0)w=&d; if(!w)continue; Sols*o=memo[key(*w)];double m=o->best();vector<Sol> nv;for(auto&t:o->v)if(t.b<m+.01)o->dead.insert(t.e);else nv.push_back(t);o->v=nv;cutout=true;} if(!cutout)return false; continue; }
   if(!any)return true; bool tie=false;for(auto&p:pr)if(p!=pr[0])tie=true; bool ok=true;for(int e=NS;e<NE;e++)if(pr[0][e-NS]!=Y[e])ok=false; R.verdict=weak||tie?(ok?-3:-2):ok; return true; } };
 double hb1=1e9; (void)hb1;
 if(inv_){ for(int eff=1;eff<=4&&!late();eff++){ int k=0; for(auto&f:frames){ if(late())break; if(k++>=(eff<=2?40:eff==3?12:6))break; double fb=f.b; for(auto&d:f.d){ if(late())break; Sols*s=memo[key(d)]; if(eff>1&&!s->v.empty()&&(eff>=3||s->best()<12))continue; Pool*P=place(d,eff); double left=T0+TL-now(); if(eff==4){forward(*P,d.d,4,now()+left/4,*s);if(!s->v.empty())continue;left=T0+TL-now();} need(*P,d.d,now()+(eff<=2?min(left/4,.4):eff==3?min(left/3,1.):left/2),*s,eff); if(s->v.empty())break; } } if(finish(false))break; } }
 else { // supply only, size after size over all frames
  for(int s=0;s<=7&&!late();s++){ set<Sols*> did; int k=0; for(auto&f:frames){ if(late()||k++>=(s<2?40:s==2?20:s==3?12:6))break; for(auto&d:f.d){ if(late())break; Sols*o=memo[key(d)]; if(!did.insert(o).second||!o->v.empty())continue; U b=tests; Pool*P=place(d,s<3?1:3,s); forward(*P,d.d,s,T0+TL,*o); static map<Sols*,U> cum; if(s==0)cum[o]=0; cum[o]+=tests-b; if(!o->v.empty())o->rank=max<U>(1,cum[o]); } }
   if(joint){ // without a cut two laws are only found together: the pairs before this one must have been tried too
    for(auto&f:frames)if(f.d.size()>1){double pr=1;bool k=true;for(auto&d:f.d){Sols*o=memo[key(d)];if(o->v.empty())k=false;else pr*=o->rank;}if(k&&pr*4e-9>T0+TL-now())for(auto&d:f.d){Sols*o=memo[key(d)];if(o->v.size()&&o->rank>64)o->v.clear();}} }
   if(finish(false))break; } }
 R.cpu=now()-T0; R.tests=tests; finish(true); for(auto&p:PL)delete p.second;PL.clear();for(auto&p:AP)delete p.second;delete GP;for(auto&m:memo)delete m.second; return R; }
int main(int c,char**v){ FILE*f=fopen(v[1],"r"); string arm=v[2]; TL=atof(v[3]); int part=c>4?atoi(v[4]):0,of=c>5?atoi(v[5]):1; const char*only=c>6?v[6]:0; inv_=arm[0]=='G'||arm[0]=='X'; human=arm[0]=='H'; joint=arm[0]=='W'; noform=arm[0]=='N'; if(noform)inv_=true;
 sr.push_back({0,-1,-1}); char id[99];int n,idx=0; while(fscanf(f,"%s %d",id,&n)==2){ X.assign(n,{});Y.assign(n,{});NE=n;for(int e=0;e<n;e++){int k;if(fscanf(f,"%d",&k)!=1)return 1;X[e].resize(k);for(I&a:X[e])if(fscanf(f,"%d",&a)!=1)return 1;if(fscanf(f,"%d",&k)!=1)return 1;Y[e].resize(k);for(I&a:Y[e])if(fscanf(f,"%d",&a)!=1)return 1;}
  if(only&&strcmp(only,id))continue; if(idx++%of!=part)continue; double t=now();
  // list terms of at most two existing operations, one kept per behaviour
  sr.resize(1);srcs={0};set<vector<V>> sb;sb.insert(X);ar.clear();ix.clear();HB.clear();banned.clear(); auto tr=[&](S s){sr.push_back(s);int q=sr.size()-1;vector<V> o;for(auto&x:X)o.push_back(lrun(q,x));if(sb.insert(o).second)srcs.push_back(q);else sr.pop_back();}; for(int o=1;o<=12;o++)tr({o,0,0});tr({13,0,0}); vector<int> l1=srcs; for(int a:l1)if(a){for(int o=1;o<=12;o++)tr({o,a,0});tr({13,0,a});tr({13,a,0});tr({14,0,a});tr({14,a,0});}
  Out r=solve(); double cpu=now()-t; auto pr=[&](const char*a,Out&r,double cpu){printf("{\"id\":\"%s\",\"arm\":\"%s\",\"v\":%d,\"cpu\":%.3f,\"tests\":%llu,\"bits\":%.1f,\"laws\":%d,\"joint\":%.3e,\"formed\":",id,a,r.verdict,cpu,r.tests,r.b,(int)r.f.d.size(),r.joint); set<int> fo;for(int e:r.law)formed(e,fo);for(auto&p:r.f.p)if(p.k=='K')formed(p.w,fo);printf("%d,\"law\":\"%s\"}\n",(int)fo.size(),r.s.c_str());fflush(stdout);return fo;};
  set<int> fo=pr(arm.c_str(),r,cpu); if(arm[0]=='X'&&r.verdict==1&&!fo.empty()){banned=fo;t=now();Out q=solve();pr("X-",q,now()-t);} } }
