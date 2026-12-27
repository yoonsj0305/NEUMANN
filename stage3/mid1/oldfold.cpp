// The frozen list language (l3lst.py) searched by a compiled program, to ask whether its failures are only a lack of computation.
// Same leaves, operations, equivalence rule and two forms: D  y = t(xs)   F  y(h:t) = R(h, y(t)), base (), (0), (1). No size limit but time and memory.
// g++ -O3 -march=native -std=c++17 oldfold.cpp -o oldfold ; ./oldfold <data> <cpu s per task> <part> <of> [only ids file]
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <vector>
#include <string>
#include <set>
#include <fstream>
#include <unordered_map>
#include <algorithm>
using namespace std; typedef unsigned long long U; typedef int I;
// value: number (n>=0) or list; stored flat: tag -2 list then length, items; -1 none
struct Val{I k;vector<I> v;}; // k: -1 none, -2 list, >=0 number
const I BL=60,BN=1000000; const char*UN[]={"hd","rev","sort","tail","init","evens","odds","rotl","rotr","dup","dedup","head","last","inc","dec","dbl","half","sq"}; const char*BI[]={"cons","cat","il","add","sub","mul","div","mod","max","min"};
double now(){timespec t;clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t);return t.tv_sec+t.tv_nsec*1e-9;}
bool un(int o,const Val&a,Val&r){ r.v.clear(); if(o>=13){if(a.k<0)return false;long long x=a.k,v=o==13?x+1:o==14?max(0LL,x-1):o==15?2*x:o==16?x/2:x*x;if(v>BN)return false;r.k=v;return true;} if(a.k!=-2)return false; const auto&s=a.v;int n=s.size(); if(o==0){if(!n)return false;r.k=s[0];return true;} r.k=-2;
 switch(o){case 1:r.v.assign(s.rbegin(),s.rend());break;case 2:r.v=s;sort(r.v.begin(),r.v.end());break;case 3:if(n)r.v.assign(s.begin()+1,s.end());break;case 4:if(n)r.v.assign(s.begin(),s.end()-1);break;case 5:for(int i=0;i<n;i+=2)r.v.push_back(s[i]);break;case 6:for(int i=1;i<n;i+=2)r.v.push_back(s[i]);break;
 case 7:if(n){r.v.assign(s.begin()+1,s.end());r.v.push_back(s[0]);}break;case 8:if(n){r.v.push_back(s[n-1]);r.v.insert(r.v.end(),s.begin(),s.end()-1);}break;case 9:for(I t:s){r.v.push_back(t);r.v.push_back(t);}break;case 10:for(I t:s)if(find(r.v.begin(),r.v.end(),t)==r.v.end())r.v.push_back(t);break;case 11:if(n)r.v.push_back(s[0]);break;case 12:if(n)r.v.push_back(s[n-1]);break;} return (int)r.v.size()<=BL; }
bool bi(int o,const Val&a,const Val&b,Val&r){ r.v.clear(); if(o==0){if(a.k<0||b.k!=-2||(int)b.v.size()>=BL)return false;r.k=-2;r.v.push_back(a.k);r.v.insert(r.v.end(),b.v.begin(),b.v.end());return true;} if(o<=2){if(a.k!=-2||b.k!=-2||(int)(a.v.size()+b.v.size())>BL)return false;r.k=-2;if(o==1){r.v=a.v;r.v.insert(r.v.end(),b.v.begin(),b.v.end());}else for(size_t i=0;i<max(a.v.size(),b.v.size());i++){if(i<a.v.size())r.v.push_back(a.v[i]);if(i<b.v.size())r.v.push_back(b.v[i]);}return true;}
 if(a.k<0||b.k<0)return false; long long x=a.k,y=b.k,v; switch(o){case 3:v=x+y;break;case 4:v=max(0LL,x-y);break;case 5:v=x*y;break;case 6:if(!y)return false;v=x/y;break;case 7:if(!y)return false;v=x%y;break;case 8:v=max(x,y);break;default:v=min(x,y);} if(v>BN)return false; r.k=v;return true; }
struct T{int o,a,b;}; vector<T> Tm; string sh(int i){T&t=Tm[i];if(t.a<0){return t.o==-1?"xs/h":t.o==-2?"Y":t.o==-3?"nil":to_string(t.o);}if(t.b<0)return string(UN[t.o])+"("+sh(t.a)+")";return string(BI[t.o])+"("+sh(t.a)+","+sh(t.b)+")";}
bool ev(int i,const Val&x,const Val&Y,Val&r){T t=Tm[i];if(t.a<0){if(t.o==-1)r=x;else if(t.o==-2)r=Y;else if(t.o==-3){r.k=-2;r.v.clear();}else{r.k=t.o;r.v.clear();}return true;}Val a;if(!ev(t.a,x,Y,a))return false;if(t.b<0)return un(t.o,a,r);Val b;if(!ev(t.b,x,Y,b))return false;return bi(t.o,a,b,r);}
typedef vector<Val> Vec; U hs(const Vec&v){U s=1469598103934665603ULL;auto m=[&](U x){s=(s^x)*0x9E3779B97F4A7C15ULL;s^=s>>31;};for(auto&e:v){m((U)(unsigned)e.k+7);if(e.k==-2){m(e.v.size());for(I x:e.v)m(x);}}return s;}
vector<vector<I>> X,Y;int NE,NS=16;unsigned rs=7;int rnd(int n){rs=rs*1103515245+12345;return (rs>>8)%n;}
bool fold(int R,int base,const vector<I>&x,vector<I>&o){Val y;y.k=-2;if(base)y.v={base-1};for(int i=(int)x.size()-1;i>=0;i--){Val h,r;h.k=x[i];if(!ev(R,h,y,r)||r.k!=-2)return false;y=r;}o=y.v;return true;}
struct Res{int t,base;int sz;};
bool hasY(int i){T&t=Tm[i];if(t.a<0)return t.o==-2;return hasY(t.a)||(t.b>=0&&hasY(t.b));}
Res search(bool F,double until,int&full,U&cnt,int&ambi){ Tm.clear(); int P=F?24:NS; vector<Vec> pv; unordered_map<U,int> seen; vector<int> lv; Vec tgt(NS); for(int e=0;e<NS;e++){tgt[e].k=-2;tgt[e].v=Y[e];} U ht=hs(tgt); Res none{-1,0,0}; vector<int> hsz,yi; 
 auto test=[&](const Vec&v,int t)->int{cnt++; if(!F)return hs(v)==ht?0:-1; for(auto&e:v)if(e.k!=-1&&e.k!=-2)return -1; if(!hasY(t))return -1; for(int b=0;b<3;b++){bool k=true;vector<I> o;for(int e=0;e<NS&&k;e++)k=fold(t,b,X[e],o)&&o==Y[e];if(k)return b;}return -1;};
 Vec a(P),b(P); int ids=0; auto leaf=[&](int o,const Vec&v){U h=hs(v);if(seen.count(h))return -1;Tm.push_back({o,-1,-1});seen[h]=pv.size();pv.push_back(v);return (int)pv.size()-1;};
 if(F){ vector<I> hv; vector<Val> ys; for(int e=0;e<NS;e++){for(I x:X[e])hv.push_back(x);for(size_t k=0;k<=Y[e].size();k++){Val z;z.k=-2;z.v.assign(Y[e].begin()+k,Y[e].end());if((int)z.v.size()<=BL)ys.push_back(z);}} Val nil;nil.k=-2;ys.push_back(nil);if(hv.empty())hv.push_back(0); for(int i=0;i<P;i++){a[i].k=hv[rnd(hv.size())];b[i]=ys[rnd(ys.size())];} leaf(-1,a);leaf(-2,b);} else {for(int e=0;e<NS;e++){a[e].k=-2;a[e].v=X[e];}leaf(-1,a);} 
 Vec c(P);for(auto&e:c)e.k=-2;leaf(-3,c);for(int k=0;k<10;k++){for(auto&e:c){e.k=k;e.v.clear();}leaf(k,c);} (void)ids; lv={0,(int)pv.size()}; for(int i=0;i<(int)pv.size();i++){int r=test(pv[i],i);if(r>=0)return {i,r,0};} full=0;
 const size_t MAXN=600000; Vec w(P); for(int s=1;;s++){ auto put=[&](int o,int x,int y)->int{ bool any=false;for(int i=0;i<P;i++)if(w[i].k!=-1)any=true;if(!any)return -1;U h=hs(w);if(seen.count(h))return -1; Tm.push_back({o,x,y}); int id=Tm.size()-1; int r=test(w,id); if(r>=0)return r; if(pv.size()<MAXN&&pv.size()==(size_t)id){seen[h]=id;pv.push_back(w);}else{Tm.pop_back();if(seen.size()<4000000)seen[h]=-1;} return -1;};
  bool stop=false; for(int i=lv[s-1];i<lv[s];i++){ if(now()>until){stop=true;break;} for(int o=0;o<18;o++){bool ok=true;for(int p=0;p<P;p++){if(pv[i][p].k==-1||!un(o,pv[i][p],w[p])){w[p].k=-1;w[p].v.clear();if(!F){ok=false;break;}}}if(!ok)continue;int r=put(o,i,-1);if(r>=0)return {(int)Tm.size()-1,r,s};} }
  for(int i=0;i<s&&!stop;i++){int j=s-1-i;for(int x=lv[i];x<lv[i+1]&&!stop;x++){for(int y=lv[j];y<lv[j+1];y++){ if((y&255)==0&&now()>until){stop=true;break;} for(int o=0;o<10;o++){bool ok=true;for(int p=0;p<P;p++){if(pv[x][p].k==-1||pv[y][p].k==-1||!bi(o,pv[x][p],pv[y][p],w[p])){w[p].k=-1;w[p].v.clear();if(!F){ok=false;break;}}}if(!ok)continue;int r=put(o,x,y);if(r>=0)return {(int)Tm.size()-1,r,s};} } } }
  if(stop||pv.size()>=MAXN){if(!stop)full=s;return none;} full=s; lv.push_back(pv.size()); if(lv[s]==lv[s+1])return none; } }
int main(int c,char**v){ FILE*f=fopen(v[1],"r");double TL=atof(v[2]);int part=atoi(v[3]),of=atoi(v[4]);set<string> only;if(c>5){ifstream g(v[5]);string s;while(g>>s)only.insert(s);} char id[99];int n,k=0;while(fscanf(f,"%s %d",id,&n)==2){X.assign(n,{});Y.assign(n,{});NE=n;for(int e=0;e<n;e++){int m;if(fscanf(f,"%d",&m)!=1)return 1;X[e].resize(m);for(I&a:X[e])if(fscanf(f,"%d",&a)!=1)return 1;if(fscanf(f,"%d",&m)!=1)return 1;Y[e].resize(m);for(I&a:Y[e])if(fscanf(f,"%d",&a)!=1)return 1;}
  if(!only.empty()&&!only.count(id))continue; if(k++%of!=part)continue; double t=now();int fd=0,ff=0,am=0;U cn=0;Res d=search(false,t+TL/2,fd,cn,am);string s;int ok=-1;bool F=false;Res r=d; if(d.t<0){r=search(true,t+TL,ff,cn,am);F=true;} if(r.t>=0){s=sh(r.t);ok=1;for(int e=NS;e<NE;e++){if(F){vector<I> o;if(!fold(r.t,r.base,X[e],o)||o!=Y[e])ok=0;}else{Val x,y,z;x.k=-2;x.v=X[e];y.k=-1;if(!ev(r.t,x,y,z)||z.k!=-2||z.v!=Y[e])ok=0;}}} printf("{\"id\":\"%s\",\"v\":%d,\"cpu\":%.2f,\"form\":\"%s\",\"size\":%d,\"all_D_up_to\":%d,\"all_F_up_to\":%d,\"tests\":%llu,\"law\":\"%s\"}\n",id,ok,now()-t,r.t<0?"":F?"F":"D",r.sz,fd,ff,cn,s.c_str());fflush(stdout);} }
