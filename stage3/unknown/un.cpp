// One unknown operation, shared by many problems none of which is solved. g++ -O3 -march=native -ffast-math -std=c++17 -shared -fPIC un.cpp -o un.so
// Given by people: 13+2 known operations; a problem is a known surrounding with the unknown standing in it once; the unknown reads a list in order and writes 0-2 symbols at each place, depending on what it carries.
// Not given: what it carries, when that changes, what it writes, and which surrounding any problem has.
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <ctime>
#include <string>
#include <vector>
#include <map>
#include <unordered_map>
#include <unordered_set>
#include <algorithm>
#include <random>
#include <array>
#include <functional>
#include <cstring>
extern "C" {
#include "mach.c"
}
#undef MK
#undef MJ
using namespace std; typedef string S; typedef vector<int> VI; typedef float F; const int CAP=48;
double cpu(){timespec t;clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t);return t.tv_sec+t.tv_nsec*1e-9;}
// ---- known operations on lists of 4 symbols
enum{REV,SORT,TAIL,INIT,EVENS,ODDS,ROTL,ROTR,DUP,DEDUP,HEAD,LAST,INC,NU}; const char*UNM[]={"rev","sort","tail","init","evens","odds","rotl","rotr","dup","dedup","head","last","inc"};
S un(int o,const S&a){S r;int n=a.size();switch(o){case REV:r=S(a.rbegin(),a.rend());break;case SORT:r=a;sort(r.begin(),r.end());break;case TAIL:if(n)r=a.substr(1);break;case INIT:if(n)r=a.substr(0,n-1);break;case EVENS:for(int i=0;i<n;i+=2)r+=a[i];break;case ODDS:for(int i=1;i<n;i+=2)r+=a[i];break;
 case ROTL:if(n)r=a.substr(1)+a[0];break;case ROTR:if(n)r=S(1,a[n-1])+a.substr(0,n-1);break;case DUP:for(char c:a){r+=c;r+=c;}break;case DEDUP:for(char c:a)if(r.find(c)==S::npos)r+=c;break;case HEAD:if(n)r=a.substr(0,1);break;case LAST:if(n)r=a.substr(n-1);break;case INC:r=a;for(char&c:r)c=(c+1)&3;break;}return r;}
S bin(int o,const S&a,const S&b){if(!o)return a+b;S r;for(size_t i=0;i<max(a.size(),b.size());i++){if(i<a.size())r+=a[i];if(i<b.size())r+=b[i];}return r;}
S runm(const Mach&m,const S&x,bool&ok){static uint8_t o[8192];int n=machrun(&m,(const uint8_t*)x.data(),x.size(),o,8000);ok=n>=0;return ok?S((char*)o,n):S();}
struct T{int o,a,b;int c;}; vector<T> K; int KL[5]; // known programs with at most 3 operations: o=-1 the input, 0..12, 20 cat, 21 il
void known(){ if(!K.empty())return; K.push_back({-1,-1,-1,0});KL[0]=0;KL[1]=1; for(int s=1;s<=3;s++){ for(int i=KL[s-1];i<KL[s];i++)for(int o=0;o<NU;o++)K.push_back({o,i,-1,s}); for(int i=0;i<s;i++){int j=s-1-i;for(int a=KL[i];a<KL[i+1];a++)for(int b=KL[j];b<KL[j+1];b++)for(int o=0;o<2;o++)K.push_back({20+o,a,b,s});} KL[s+1]=K.size(); } }
S kn(int i){T&t=K[i];return t.o<0?"x":t.o<20?S(UNM[t.o])+"("+kn(t.a)+")":S(t.o==20?"cat(":"il(")+kn(t.a)+","+kn(t.b)+")";}
typedef vector<S> VS; struct HV{size_t operator()(const VS&v)const{size_t h=7;hash<S> f;for(auto&s:v)h=h*1000003^f(s);return h;}};
struct Ev{vector<VS> v;vector<int> prog,cost;}; // distinct behaviours of the known programs on some inputs, shortest first
void evalK(const VS&x,Ev&e,int most=3){ known(); vector<VS> all(KL[most+1]); unordered_set<VS,HV> sn; for(int i=0;i<KL[most+1];i++){T&t=K[i];VS&r=all[i];if(t.o<0)r=x;else{r.resize(x.size());for(size_t q=0;q<x.size();q++)r[q]=t.o<20?un(t.o,all[t.a][q]):bin(t.o-20,all[t.a][q],all[t.b][q]);} bool k=true;for(auto&s:r)if((int)s.size()>CAP)k=false; if(k&&sn.insert(r).second){e.v.push_back(r);e.prog.push_back(i);e.cost.push_back(t.c);} } }
// ---- one problem: surroundings that can be undone. y = A(z), z = unknown(u), u = B(x)
struct Cand{int z,u;F lp;}; struct Case{ int m; VS x,y; Ev e; vector<VS> z; vector<int> zc; vector<S> zs; vector<Cand> c; bool known=false; int hint=-1; F null; vector<vector<int>> uq,zq; vector<vector<int>> uid,zid; /* per question: index among distinct */ vector<double> r; int truth=-1; };
vector<Case> C; unordered_map<S,int> SI; vector<S> SV; int sid(const S&s){auto i=SI.find(s);if(i!=SI.end())return i->second;SV.push_back(s);return SI[s]=SV.size()-1;}
int MOST=3; const F OPB=log(15.);
void prep(Case&c){ int m=c.m; evalK(c.x,c.e); unordered_map<VS,int,HV> zi; for(auto&v:c.e.v)if(v==c.y)c.known=true; vector<vector<int>> lv(4); auto put=[&](const VS&v,int cost,const S&how){for(auto&s:v)if((int)s.size()>CAP)return;if(cost>MOST||zi.count(v))return;zi[v]=c.z.size();c.z.push_back(v);c.zc.push_back(cost);c.zs.push_back(how);lv[cost].push_back(c.z.size()-1);}; put(c.y,0,"@");
 for(int s=0;s<MOST;s++)for(size_t k=0;k<lv[s].size();k++){int i=lv[s][k];VS v=c.z[i];S h=c.zs[i];auto sub=[&](const S&in){S r=h;r.replace(r.find('@'),1,in);return r;}; VS w(m);
  for(int o:{REV,ROTL,ROTR,INC,DUP}){bool ok=true;for(int q=0;q<m&&ok;q++){const S&a=v[q];if(o==REV)w[q]=un(REV,a);else if(o==ROTL)w[q]=un(ROTR,a);else if(o==ROTR)w[q]=un(ROTL,a);else if(o==INC){w[q]=a;for(char&ch:w[q])ch=(ch+3)&3;}else{if(a.size()&1){ok=false;break;}S r;for(size_t j=0;j<a.size();j+=2){if(a[j]!=a[j+1]){ok=false;break;}r+=a[j];}w[q]=r;}}if(ok)put(w,s+1,sub(S(UNM[o])+"(@)"));}
  for(size_t g=0;g<c.e.v.size();g++){int gc=c.e.cost[g];if(s+1+gc>MOST)break;for(int o=0;o<2;o++)for(int sd=0;sd<2;sd++){bool ok=true;for(int q=0;q<m&&ok;q++){const S&a=v[q],&k=c.e.v[g][q];int n=(int)a.size()-(int)k.size();if(n<0){ok=false;break;}if(!o){if(sd){if(a.compare(n,k.size(),k))ok=false;else w[q]=a.substr(0,n);}else{if(a.compare(0,k.size(),k))ok=false;else w[q]=a.substr(k.size());}}
      else{S r;size_t na=sd?n:k.size(),nb=sd?k.size():n,p=0;for(size_t i2=0;i2<max(na,nb)&&ok;i2++){if(i2<na){if(sd)r+=a[p];else if(a[p]!=k[i2])ok=false;p++;}if(i2<nb&&ok){if(sd){if(a[p]!=k[i2])ok=false;}else r+=a[p];p++;}}w[q]=r;}}
     if(ok){S kk=kn(c.e.prog[g]);S f=o?"il(":"cat(";put(w,s+1+gc,sub(sd?f+"@,"+kk+")":f+kk+",@)"));}}} }
 for(size_t z=0;z<c.z.size();z++)for(size_t u=0;u<c.e.v.size();u++){ if(c.zc[z]+c.e.cost[u]>MOST)break; bool ok=true;for(int q=0;q<m&&ok;q++){if(c.z[z][q].size()>2*c.e.v[u][q].size())ok=false;for(int p=0;p<q&&ok;p++)if(c.e.v[u][q]==c.e.v[u][p]&&c.z[z][q]!=c.z[z][p])ok=false;} if(ok)c.c.push_back({(int)z,(int)u,-OPB*(c.zc[z]+c.e.cost[u])}); }
 c.uid.assign(m,{});c.zid.assign(m,{});c.uq.assign(m,{});c.zq.assign(m,{});c.null=0; for(int q=0;q<m;q++){unordered_map<int,int> a,b;for(auto&v:c.e.v){int s=sid(v[q]);auto i=a.find(s);if(i==a.end()){a[s]=c.uq[q].size();c.uid[q].push_back(c.uq[q].size());c.uq[q].push_back(s);}else c.uid[q].push_back(i->second);}for(auto&v:c.z){int s=sid(v[q]);auto i=b.find(s);if(i==b.end()){b[s]=c.zq[q].size();c.zid[q].push_back(c.zq[q].size());c.zq[q].push_back(s);}else c.zid[q].push_back(i->second);} c.null-=log(24.)+c.y[q].size()*log(4.);} }
// ---- the unknown. what it may write at a place: nothing | one symbol | two
inline int cls1(int a){return 1+a;} inline int cls2(int a,int b){return 5+a*4+b;}
struct Model{ virtual void probs(const S&u,vector<array<F,21>>&p)=0; virtual ~Model(){} };
mt19937 rg;
static bool GS=true;
struct Net:Model{ // a small recurrent network from the front and one from the back; the picture they carry is not named
 static const int H=20,G=32; int NP; vector<F> w,g,m1,m2; int step=0; int oWf,oUf,obf,oWb,oUb,obb,oA,obA,oO,obO; vector<vector<F>> hf,hb,hh; F lr=3e-3;
 Net(int seed){ mt19937 r(seed);int p=0;auto al=[&](int n){int q=p;p+=n;return q;};oWf=al(4*H);oUf=al(H*H);obf=al(H);oWb=al(4*H);oUb=al(H*H);obb=al(H);oA=al((2*H+4)*G);obA=al(G);oO=al(G*21);obO=al(21);NP=p;w.resize(p);g.assign(p,0);m1.assign(p,0);m2.assign(p,0);normal_distribution<F> N(0,1);for(int i=0;i<p;i++)w[i]=N(r);auto sc=[&](int o,int n,F s){for(int i=0;i<n;i++)w[o+i]*=s;};sc(oWf,4*H,.7);sc(oUf,H*H,.9/sqrt((F)H));sc(obf,H,.3);sc(oWb,4*H,.7);sc(oUb,H*H,.9/sqrt((F)H));sc(obb,H,.3);sc(oA,(2*H+4)*G,.25);sc(obA,G,.2);sc(oO,G*21,.05);for(int i=0;i<21;i++)w[obO+i]=0; }
 // a first guess that is only: mostly one thing is written for one thing read. the same guess is given to every arm
 static F first(int a,int c){return !GS?-3.04f:c==0?log(.3):c<5?(c-1==a?log(.4):log(.05)):log(.15/16);}
 void fwd(const S&u,vector<array<F,21>>&p){ int n=u.size();if((int)hf.size()<n+2){hf.resize(n+2,vector<F>(H));hb.resize(n+2,vector<F>(H));hh.resize(n+2,vector<F>(G));} fill(hf[0].begin(),hf[0].end(),0);fill(hb[n].begin(),hb[n].end(),0);
  for(int t=0;t<n;t++){const F*W=&w[oWf+u[t]*H];for(int i=0;i<H;i++){F s=W[i]+w[obf+i];const F*U=&w[oUf+i*H];for(int j=0;j<H;j++)s+=U[j]*hf[t][j];hf[t+1][i]=tanhf(s);}} // hf[t]: what is carried before place t
  for(int t=n-1;t>0;t--){const F*W=&w[oWb+u[t]*H];for(int i=0;i<H;i++){F s=W[i]+w[obb+i];const F*U=&w[oUb+i*H];for(int j=0;j<H;j++)s+=U[j]*hb[t][j];hb[t-1][i]=tanhf(s);}} // hb[t-1]: carried from behind place t-1
  if(n){} p.resize(n); for(int t=0;t<n;t++){ const vector<F>&b=hb[t]; F z[21];for(int i=0;i<G;i++){const F*A=&w[oA+i*(2*H+4)];F s=w[obA+i]+A[2*H+u[t]];for(int j=0;j<H;j++)s+=A[j]*hf[t][j]+A[H+j]*b[j];hh[t][i]=tanhf(s);} F mx=-1e9;for(int c=0;c<21;c++){const F*O=&w[oO+c*G];F s=w[obO+c]+first(u[t],c);for(int i=0;i<G;i++)s+=O[i]*hh[t][i];z[c]=s;mx=max(mx,s);}F q=0;for(int c=0;c<21;c++)q+=(z[c]=expf(z[c]-mx));for(int c=0;c<21;c++)p[t][c]=z[c]/q; } }
 void probs(const S&u,vector<array<F,21>>&p)override{fwd(u,p);}
 void back(const S&u,const vector<array<F,21>>&d){ // d = target share - said share, at every place
  int n=u.size(); vector<vector<F>> df(n+1,vector<F>(H,0)),db(n+1,vector<F>(H,0)); for(int t=0;t<n;t++){F dh[G]={0};for(int c=0;c<21;c++){F e=d[t][c];if(fabsf(e)<1e-7)continue;F*O=&g[oO+c*G];const F*w0=&w[oO+c*G];g[obO+c]+=e;for(int i=0;i<G;i++){O[i]+=e*hh[t][i];dh[i]+=e*w0[i];}}for(int i=0;i<G;i++){F e=dh[i]*(1-hh[t][i]*hh[t][i]);F*A=&g[oA+i*(2*H+4)];const F*w0=&w[oA+i*(2*H+4)];g[obA+i]+=e;A[2*H+u[t]]+=e;for(int j=0;j<H;j++){A[j]+=e*hf[t][j];A[H+j]+=e*hb[t][j];df[t][j]+=e*w0[j];db[t][j]+=e*w0[H+j];}}}
  for(int t=n;t>0;t--)for(int i=0;i<H;i++){F e=df[t][i]*(1-hf[t][i]*hf[t][i]);if(e==0)continue;g[oWf+u[t-1]*H+i]+=e;g[obf+i]+=e;F*U=&g[oUf+i*H];const F*w0=&w[oUf+i*H];for(int j=0;j<H;j++){U[j]+=e*hf[t-1][j];df[t-1][j]+=e*w0[j];}}
  for(int t=0;t<n-1;t++)for(int i=0;i<H;i++){F e=db[t][i]*(1-hb[t][i]*hb[t][i]);if(e==0)continue;g[oWb+u[t+1]*H+i]+=e;g[obb+i]+=e;F*U=&g[oUb+i*H];const F*w0=&w[oUb+i*H];for(int j=0;j<H;j++){U[j]+=e*hb[t+1][j];db[t+1][j]+=e*w0[j];}} }
 void move(F n){ step++;F a=1-powf(.9,step),b=1-powf(.999,step);F q=0;for(F v:g)q+=v*v;q=sqrtf(q)/n;F cl=q>5?5/q:1;for(int i=0;i<NP;i++){F v=g[i]/n*cl;m1[i]=.9f*m1[i]+.1f*v;m2[i]=.999f*m2[i]+.001f*v*v;w[i]+=lr*(m1[i]/a)/(sqrtf(m2[i]/b)+1e-8f);g[i]=0;} } };
struct Win:Model{ // no network: how often what is written, by the symbol and its two neighbours on each side; short neighbourhoods stand in for rare long ones
 vector<array<F,21>> a[3]; Win(){for(int k=0;k<3;k++)a[k].assign(k==0?4:k==1?4*25:4*625,array<F,21>{});} 
 static int key(const S&u,int t,int k){int n=u.size();auto at=[&](int i){return i<0||i>=n?4:u[i];};return k==0?u[t]:k==1?u[t]*25+at(t-1)*5+at(t+1):u[t]*625+(at(t-1)*5+at(t+1))*25+at(t-2)*5+at(t+2);}
 void probs(const S&u,vector<array<F,21>>&p)override{ int n=u.size();p.resize(n);for(int t=0;t<n;t++){F q[21];for(int c=0;c<21;c++)q[c]=expf(Net::first(u[t],c));for(int k=0;k<3;k++){auto&v=a[k][key(u,t,k)];F s=0;for(F z:v)s+=z;F pr=k==0?4:2;for(int c=0;c<21;c++)q[c]=(v[c]+pr*q[c])/(s+pr);}F s=0;for(F z:q)s+=z;for(int c=0;c<21;c++)p[t][c]=q[c]/s;} }
 void clear(){for(auto&v:a)for(auto&z:v)z.fill(0);} void add(const S&u,int t,const array<F,21>&d,F w){for(int k=0;k<3;k++){auto&v=a[k][key(u,t,k)];for(int c=0;c<21;c++)v[c]+=w*d[c];}} };
// log probability that u is turned into z, and, if wanted, what was written where
F way(const vector<array<F,21>>&p,const S&z,vector<array<F,21>>*post=0){ int n=p.size(),m=z.size();if(m>2*n)return -1e9; static vector<vector<double>> f;if((int)f.size()<n+1)f.resize(n+1);for(int i=0;i<=n;i++)f[i].assign(m+1,0);f[0][0]=1;double sc=0; for(int i=0;i<n;i++){const auto&q=p[i];auto&g=f[i+1];int lo=max(0,m-2*(n-i)),hi=min(m,2*i);double t=0;for(int j=lo;j<=hi;j++){double v=f[i][j];if(v==0)continue;g[j]+=v*q[0];if(j<m){g[j+1]+=v*q[1+z[j]];if(j+1<m)g[j+2]+=v*q[5+z[j]*4+z[j+1]];}}for(double v:g)t=max(t,v);if(t<=0)return -1e9;for(double&v:g)v/=t;sc+=log(t);} double e=f[n][m];if(e<=0)return -1e9;
 if(post){ post->assign(n,array<F,21>{});vector<double> b(m+1,0),b2;b[m]=1;for(int i=n-1;i>=0;i--){const auto&q=p[i];b2.assign(m+1,0);double tot=0;auto&o=(*post)[i];for(int j=0;j<=m;j++){double v=q[0]*b[j],a=0,d=0;if(j<m)a=q[1+z[j]]*b[j+1];if(j+1<m)d=q[5+z[j]*4+z[j+1]]*b[j+2];b2[j]=v+a+d;double w=f[i][j];if(w==0)continue;o[0]+=w*v;tot+=w*(v+a+d);if(j<m)o[1+z[j]]+=w*a;if(j+1<m)o[5+z[j]*4+z[j+1]]+=w*d;}for(F&v:o)v/=tot;double t=0;for(double v:b2)t=max(t,v);for(double&v:b2)v/=t;b=b2;} }
 return sc+log(e); }
F HINT=4;
// how well each surrounding fits, given the present unknown -> share of belief; the rest of the belief is `none of these`
double believe(Case&c,Model&M,F heat){ if(c.truth>=0){c.r.assign(c.c.size(),0);c.r[c.truth]=1;return 0;} int m=c.m; vector<vector<F>> tb(m); vector<array<F,21>> p; vector<F> tot(c.c.size()); for(size_t i=0;i<c.c.size();i++)tot[i]=c.c[i].lp; F best=-1e30; for(int q=0;q<m;q++){ int nz=c.zq[q].size();auto&t=tb[q];t.assign(c.uq[q].size()*nz,1); vector<char> done(c.uq[q].size(),0);vector<vector<array<F,21>>> pp(c.uq[q].size()); for(size_t i=0;i<c.c.size();i++){ if(tot[i]<-1e8)continue; int u=c.uid[q][c.c[i].u],z=c.zid[q][c.c[i].z];F&v=t[u*nz+z];if(v>0){if(!done[u]){M.probs(SV[c.uq[q][u]],pp[u]);done[u]=1;}v=min<F>(way(pp[u],SV[c.zq[q][z]]),-1e-9);}tot[i]+=v; }
   if(q+1<m){F b=-1e30;for(F v:tot)b=max(b,v);for(F&v:tot)if(v<b-60)v=-1e9;} }
 for(F v:tot)best=max(best,v); if(c.hint>=0&&tot[c.hint]>-1e8){tot[c.hint]+=HINT;best=max(best,tot[c.hint]);} double s=0;c.r.resize(tot.size()); F nl=c.null-3*OPB; double top=max(best,nl); for(size_t i=0;i<tot.size();i++)s+=c.r[i]=tot[i]<-1e8?0:exp((tot[i]-top)*heat); double nn=exp((nl-top)*heat);s+=nn; for(double&v:c.r)v/=s; double ll=0;for(F v:tot)if(v>-1e8)ll+=exp(v-top);return top+log(ll+exp(nl-top)); }
int pick(const vector<double>&r){double u=uniform_real_distribution<double>(0,1)(rg);for(size_t i=0;i<r.size();i++){u-=r[i];if(u<0)return i;}return -1;}
double rounds_;Net*NT=0;Win*WN=0;
// both sides move together: surroundings from the unknown, the unknown from all surroundings of all problems at once
double joint(int kind,double sec,int seed,bool go_on=false,double p0=0,double p1=1){ rg.seed(seed); double t0=cpu(); int n=C.size(); vector<int> ord; vector<int> use;for(int i=0;i<n;i++)if(!C[i].known&&C[i].c.size())use.push_back(i); if(use.empty())return -1e9; Net*N=go_on&&NT?NT:new Net(seed);Win*W=go_on&&WN?WN:new Win;NT=0;WN=0;Model*M=kind==0?(Model*)N:W; vector<array<F,21>> p,d; double ll=0;int rounds=0;
 while(cpu()-t0<sec){ double part=p0+(p1-p0)*(cpu()-t0)/sec; F heat=min(1.,.4+1.2*part); if(kind==0){ int B=min<int>(12,use.size()); vector<int> b;for(int i=0;i<B;i++){if(ord.empty()){ord=use;shuffle(ord.begin(),ord.end(),rg);}b.push_back(ord.back());ord.pop_back();} for(int i:b)believe(C[i],*N,heat); N->lr=part<.7?3e-3:1e-3; for(int s=0;s<30;s++){F k=0;for(int j=0;j<24;j++){Case&c=C[b[rg()%B]];int i=pick(c.r);if(i<0)continue;int q=rg()%c.m;const S&u=SV[c.uq[q][c.uid[q][c.c[i].u]]],&z=SV[c.zq[q][c.zid[q][c.c[i].z]]];if(u.empty())continue;N->fwd(u,p);if(way(p,z,&d)<-1e8)continue;for(size_t t=0;t<p.size();t++)for(int a=0;a<21;a++)d[t][a]-=p[t][a];N->back(u,d);k++;}if(k)N->move(k);} }
  else { for(int i:use){if(cpu()-t0>sec)break;believe(C[i],*W,heat);} Win*V=new Win; for(int i:use){Case&c=C[i];if(c.r.size()!=c.c.size())continue;for(size_t j=0;j<c.r.size();j++)if(c.r[j]>.002)for(int q=0;q<c.m;q++){const S&u=SV[c.uq[q][c.uid[q][c.c[j].u]]],&z=SV[c.zq[q][c.zid[q][c.c[j].z]]];W->probs(u,p);if(way(p,z,&d)<-1e8)continue;for(size_t t=0;t<p.size();t++)V->add(u,t,d[t],c.r[j]);}} delete W;W=V;M=W; }
  rounds++; }
 rounds_=rounds;
 for(int i:use)ll+=believe(C[i],*M,1); delete NT;delete WN;NT=0;WN=0;if(kind==0){NT=N;delete W;}else{WN=W;delete N;} return ll; }
// ---- the exact side: the smallest machine for some tables, then: which problems does it explain without a single miss?
static const int SHP[]={1,1,2,1,1,2,3,1,1,3,2,2,4,1,1,4,3,2,2,3,3,3},SHE[]={1,1,2,1,1,2,2,2,3,1,1,3};
struct Pair_{S u,z;}; bool smallestm(vector<Pair_> t,Mach&out,int64_t bud=60000){ sort(t.begin(),t.end(),[](const Pair_&a,const Pair_&b){return a.u.size()!=b.u.size()?a.u.size()<b.u.size():a.u<b.u;}); vector<uint8_t> X_,Y_;vector<int> a{0},b{0};const S*pr=0;const S*pz=0;for(auto&p:t){if(p.u.empty()){if(p.z.size())return false;continue;}if(pr&&*pr==p.u){if(*pz!=p.z)return false;continue;}pr=&p.u;pz=&p.z;X_.insert(X_.end(),p.u.begin(),p.u.end());Y_.insert(Y_.end(),p.z.begin(),p.z.end());a.push_back(X_.size());b.push_back(Y_.size());} if(a.size()<2)return false; if(Y_.empty())Y_.push_back(0); int64_t nd=0;Mach o[1]; if(smallest(&X_[0],&a[0],&Y_[0],&b[0],a.size()-1,1,SHE,6,bud/4,o,1,&nd)||smallest(&X_[0],&a[0],&Y_[0],&b[0],a.size()-1,0,SHP,11,bud,o,1,&nd)){out=o[0];return true;}return false; }
int explains(const Mach&M,Case&c){ if(c.known||c.c.empty())return -1; static unordered_map<int,int> memo;memo.clear(); vector<int> zi0(SV.size()?0:0); int best=-1;F bl=-1e30; bool ok; vector<vector<int>> o(c.m); // the answer for every distinct argument, as an index among the distinct wanted ones
 for(int q=0;q<c.m;q++)o[q].assign(c.uq[q].size(),-2); for(size_t i=0;i<c.c.size();i++){ if(c.c[i].lp<=bl)continue; bool k=true;for(int q=0;q<c.m&&k;q++){int u=c.uid[q][c.c[i].u],&v=o[q][u];if(v==-2){S r=runm(M,SV[c.uq[q][u]],ok);v=-1;if(ok)for(size_t j=0;j<c.zq[q].size();j++)if(SV[c.zq[q][j]]==r){v=j;break;}}k=v==c.zid[q][c.c[i].z];}if(k){best=i;bl=c.c[i].lp;} } return best; }
void table(Case&c,int i,vector<Pair_>&t){for(int q=0;q<c.m;q++)t.push_back({SV[c.uq[q][c.uid[q][c.c[i].u]]],SV[c.zq[q][c.zid[q][c.c[i].z]]]});}
double WHOLE=25; Mach BEST;int BE;double tries,atbest; vector<int> EX;
int count_(const Mach&M,vector<int>&ex,int floor_=0){ex.assign(C.size(),-1);int n=0,left=C.size();for(size_t i=0;i<C.size();i++){ex[i]=explains(M,C[i]);n+=ex[i]>=0;left--;if(i>=7&&n==0&&floor_>1)return 0;if(n+left<=floor_)return n;}return n;}
// propose from `k` problems at a time (their surroundings drawn from the belief), check on all problems, then form again from everything explained
void settle(double sec,const vector<int>&ks,int seed){ rg.seed(seed+99); double t0=cpu(),tb=t0;BE=0;atbest=0;tries=0;EX.assign(C.size(),-1);memset(&BEST,0,sizeof BEST); vector<int> use;for(size_t i=0;i<C.size();i++)if(!C[i].known&&C[i].r.size()&&C[i].c.size())use.push_back(i);if(use.empty())return; vector<pair<double,int>> sure;for(int i:use){double m=0;for(double v:C[i].r)m=max(m,v);sure.push_back({-m,i});}sort(sure.begin(),sure.end()); int it=0;
 while(cpu()-t0<sec&&!(BE>=.55*use.size()&&cpu()-tb>max(2.,BE>=.8*use.size()?atbest:max(atbest,.2*WHOLE)))){ int k=min<int>(ks[it%ks.size()],use.size()); vector<Pair_> t; int lead=min<int>(sure.size(),max<int>(k,2+it/20)); vector<int> who; for(int g=0;g<50&&(int)who.size()<k;g++){int i=sure[rg()%lead].second;if(find(who.begin(),who.end(),i)==who.end())who.push_back(i);} bool k2=true;for(int i:who){int s=pick(C[i].r);if(s<0){k2=false;break;}table(C[i],s,t);}it++; if(!k2)continue; tries++; Mach M;if(!smallestm(t,M))continue; vector<int> ex;int e=count_(M,ex,BE); if(e<=max(BE,(int)who.size()-1))continue;
  for(int g=0;g<6&&cpu()-t0<sec*1.2;g++){ BE=e;BEST=M;EX=ex; t.clear();for(size_t i=0;i<C.size();i++)if(ex[i]>=0)table(C[i],ex[i],t); Mach M2;if(!smallestm(t,M2,300000))break;vector<int> e2;int n2=count_(M2,e2);if(n2<e||(n2==e&&!memcmp(&M2,&M,sizeof M)))break;bool same=n2==e;e=n2;M=M2;ex=e2;if(same){BE=e;BEST=M;EX=ex;break;} }
  tb=cpu();atbest=tb-t0; if(BE==(int)use.size())break; } }
extern "C" {
double cpu_(){return cpu();} double rounds__(){return rounds_;} void clear_(){C.clear();SI.clear();SV.clear();}
static S rd(const int*&b){int k=*b++;S s;for(int i=0;i<k;i++)s+=(char)*b++;return s;}
int add_(int m,const int*b){ Case c;c.m=m;for(int i=0;i<m;i++)c.x.push_back(rd(b));for(int i=0;i<m;i++)c.y.push_back(rd(b));prep(c);C.push_back(c);return c.known?-1:c.c.size(); }
// the control in which the surroundings are told: the candidate whose table is the real one
int tell_(int i,const int*b){ Case&c=C[i];if(c.known)return -1;VS u,z;for(int q=0;q<c.m;q++)u.push_back(rd(b));for(int q=0;q<c.m;q++)z.push_back(rd(b));for(size_t j=0;j<c.c.size();j++)if(c.e.v[c.c[j].u]==u&&c.z[c.c[j].z]==z)return j;return -1; } void truth_(int i,int j){C[i].truth=j;}
double joint_(int kind,double sec,int seed,int go,double p0,double p1){return joint(kind,sec,seed,go,p0,p1);} void guess_(int b){GS=b;} void hint_(int i,int j){C[i].hint=j;} void drop_(){delete NT;delete WN;NT=0;WN=0;}
void flat_(){ struct U0:Model{void probs(const S&u,vector<array<F,21>>&p)override{p.resize(u.size());for(size_t t=0;t<u.size();t++)for(int c=0;c<21;c++)p[t][c]=expf(Net::first(u[t],c));}}M;for(auto&c:C)if(!c.known&&c.c.size())believe(c,M,1); }
int settle_(double sec,const int*k,int nk,int seed,void*m,int*ex,double*info){ settle(sec,vector<int>(k,k+nk),seed);memcpy(m,&BEST,sizeof BEST);for(size_t i=0;i<C.size();i++)ex[i]=EX.size()?EX[i]:-1;info[0]=tries;info[1]=atbest;return BE; }
double rank_(int i,int j,double*top){Case&c=C[i];double v=c.r[j],n=0;*top=0;for(double r:c.r){n+=r>v;*top=max(*top,r);}return n;} double belief_(int i,int j){return C[i].r.size()?C[i].r[j]:-1;} int best_(int i){Case&c=C[i];return c.r.empty()?-1:max_element(c.r.begin(),c.r.end())-c.r.begin();}
void cand_(int i,int j,char*o,int n){Case&c=C[i];S h=c.zs[c.c[j].z];h.replace(h.find('@'),1,"?("+kn(c.e.prog[c.c[j].u])+")");snprintf(o,n,"%s",h.c_str());}
int machsz(){return sizeof(Mach);}
// a new problem, the formed operation now known: the shortest program that holds it and answers everything shown -> its answers on the later lists. returns the number of known operations around it, -1 none
int use_(const void*mm,int m,int nl,const int*b,int*out,char*txt){ known();Mach M=*(const Mach*)mm; VS x,y,l;for(int i=0;i<m;i++)x.push_back(rd(b));for(int i=0;i<m;i++)y.push_back(rd(b));for(int i=0;i<nl;i++)l.push_back(rd(b)); Ev e;evalK(x,e); struct N{int o,a,b,k;VS v;int c;}; vector<N> A;vector<int> lv(1,0);unordered_set<VS,HV> sn; int hit=-1;
 auto put=[&](N n){for(auto&s:n.v)if((int)s.size()>CAP)return false;if(!sn.insert(n.v).second)return false;A.push_back(n);if(n.v==y){hit=A.size()-1;return true;}return false;}; bool ok;
 for(int s=0;s<=3&&hit<0;s++){ for(size_t g=0;g<e.v.size()&&hit<0;g++)if(e.cost[g]==s){N n{-2,-1,-1,e.prog[g],VS(m),s};bool k=true;for(int q=0;q<m&&k;q++)n.v[q]=runm(M,e.v[g][q],k);if(k)put(n);} int hi=A.size();
  for(int i=0;i<hi&&hit<0;i++)if(A[i].c==s-1&&s)for(int o=0;o<NU&&hit<0;o++){N n{o,i,-1,-1,VS(m),s};for(int q=0;q<m;q++)n.v[q]=un(o,A[i].v[q]);put(n);} 
  for(int i=0;i<hi&&hit<0;i++)for(size_t g=0;g<e.v.size()&&hit<0;g++){if(A[i].c+e.cost[g]+1!=s)continue;for(int o=0;o<4&&hit<0;o++){N n{20+o,i,-1,e.prog[g],VS(m),s};for(int q=0;q<m;q++)n.v[q]=o&1?bin(o>>1,e.v[g][q],A[i].v[q]):bin(o>>1,A[i].v[q],e.v[g][q]);put(n);}} }
 (void)ok; if(hit<0)return -1; struct R{static S k(int i,const S&x){T&t=K[i];return t.o<0?x:t.o<20?un(t.o,k(t.a,x)):bin(t.o-20,k(t.a,x),k(t.b,x));}}; for(int i=0;i<nl;i++){ function<S(int,bool&)> f=[&](int j,bool&k)->S{N&n=A[j];if(n.o==-2){S u=R::k(n.k,l[i]);return runm(M,u,k);}S a=f(n.a,k);if(n.o<20)return un(n.o,a);S g=R::k(n.k,l[i]);int o=n.o-20;return o&1?bin(o>>1,g,a):bin(o>>1,a,g);};bool k=true;S r=f(hit,k);if(!k||r.size()>900){*out++=-1;continue;}*out++=r.size();for(char ch:r)*out++=ch;}
 function<S(int)> w=[&](int j)->S{N&n=A[j];if(n.o==-2)return "?("+kn(n.k)+")";S a=w(n.a);if(n.o<20)return S(UNM[n.o])+"("+a+")";S g=kn(n.k);int o=n.o-20;return S(o>>1?"il(":"cat(")+(o&1?g+","+a:a+","+g)+")";};snprintf(txt,400,"%s",w(hit).c_str()); return A[hit].c; }
// known operations alone (at most three)
int plain_(int m,const int*b){VS x,y;for(int i=0;i<m;i++)x.push_back(rd(b));for(int i=0;i<m;i++)y.push_back(rd(b));Ev e;evalK(x,e);for(size_t i=0;i<e.v.size();i++)if(e.v[i]==y)return e.cost[i];return -1;}
int mrun(const void*m,int n,const int*x,int*o){static uint8_t a[4096],b[8192];for(int i=0;i<n;i++)a[i]=x[i];int k=machrun((const Mach*)m,a,n,b,8000);for(int i=0;i<k;i++)o[i]=b[i];return k;}
}
