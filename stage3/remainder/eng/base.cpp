// One executable form for everything the parts say, and the parts themselves behind one interface. g++ -O3 -march=native -std=c++17 -shared -fPIC base.cpp -o base.so
// A question is always: these inputs, these wanted outputs on the first ns of them. Nothing in here ever sees a hidden answer.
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
#include <tuple>
namespace tb {
#include "table.inc"
}
using namespace std;
struct Node{ char k; int a=-1,b=-1,c=-1,o=0; double bits=0; tb::Frame f; vector<int> law; vector<tb::N> ar; vector<tb::S> sr; int root=-1,base=0; vector<array<int,3>> t; string s; };
vector<Node> ND;
bool run(int id,const vector<int>&x,vector<int>&o,int depth=0);
namespace od { using ::vector; using ::string; typedef unsigned long long U; typedef int I;
#include "old.inc"
bool lawrun(int k,const vector<I>&x,vector<I>&o){ return ::run(k,x,o,1); }
}
static int cpE(int e,map<int,int>&m,map<int,int>&ms,Node&n);
static int cpS(int s,map<int,int>&ms,Node&n){ if(s<=0)return s; auto i=ms.find(s); if(i!=ms.end())return i->second; tb::S q=tb::sr[s]; q.a=cpS(q.a,ms,n); if(q.o>=13)q.b=cpS(q.b,ms,n); n.sr.push_back(q); return ms[s]=n.sr.size()-1; }
static int cpE(int e,map<int,int>&m,map<int,int>&ms,Node&n){ if(e<0)return e; auto i=m.find(e); if(i!=m.end())return i->second; tb::N q=tb::ar[e]; if(q.k!='x'&&q.k!='u'&&q.k!='c'){ q.a=cpE(q.a,m,ms,n); if(q.k=='2')q.b=cpE(q.b,m,ms,n); if(q.k=='F'||q.k=='L')q.b=cpS(q.b,ms,n); } n.ar.push_back(q); return m[e]=n.ar.size()-1; }
bool run(int id,const vector<int>&x,vector<int>&o,int depth){ if(depth>12||x.size()>300)return false; Node&n=ND[id]; o.clear(); switch(n.k){
 case'T':{ swap(tb::ar,n.ar);swap(tb::sr,n.sr); bool g=tb::play(n.f,n.law,x,o); swap(tb::ar,n.ar);swap(tb::sr,n.sr); return g&&o.size()<=300; }
 case'L':case'F':{ vector<od::T> keep; keep.swap(od::Tm); for(auto&t:n.t)od::Tm.push_back({t[0],t[1],t[2]}); bool g; if(n.k=='L'){od::Val a,y,z;a.k=-2;a.v=x;y.k=-1;g=od::ev(n.root,a,y,z)&&z.k==-2;if(g)o=z.v;}else g=od::fold(n.root,n.base,x,o); od::Tm.swap(keep); return g; }
 case'C':{ vector<int> p,q; int a=n.a,b=n.b; if(!run(a,x,p,depth+1)||!run(b,x,q,depth+1))return false; o=p;o.insert(o.end(),q.begin(),q.end()); return true; }
 case'A':{ vector<int> p; int a=n.a,b=n.b; return run(b,x,p,depth+1)&&run(a,p,o,depth+1); }                 // a after b
 case'O':{ vector<int> p; int a=n.a,q=n.o; if(!run(a,x,p,depth+1))return false; o=tb::lap(q,p,p); return true; }
 case'I':{ vector<int> p; int a=n.a,b=n.b,c=n.c; if(!run(c,x,p,depth+1)||p.size()!=1)return false; return run(p[0]?a:b,x,o,depth+1); } } return false; }
static string say(int id){ Node&n=ND[id]; switch(n.k){ case'C':return "("+say(n.a)+" ++ "+say(n.b)+")"; case'A':return say(n.a)+" of {"+say(n.b)+"}"; case'O':return string(tb::LN[n.o])+"{"+say(n.a)+"}"; case'I':return "if <"+say(n.c)+"> then <"+say(n.a)+"> else <"+say(n.b)+">"; } return n.s; }
static void load(int n,int ns,const int*b,vector<vector<int>>&X,vector<vector<int>>&Y){ X.assign(n,{});Y.assign(n,{}); for(int e=0;e<n;e++){int k=*b++;X[e]=vector<int>(b,b+k);b+=k;} for(int e=0;e<ns;e++){int k=*b++;Y[e]=vector<int>(b,b+k);b+=k;} }
static int oldnode(int root,char k,int base,int sz){ Node n;n.k=k;n.base=base;n.s=k=='F'?"F"+to_string(base)+"["+od::sh(root)+"]":od::sh(root); map<int,int> m; function<int(int)> c=[&](int i)->int{auto q=m.find(i);if(q!=m.end())return q->second;od::T t=od::Tm[i];int a=t.a<0?-1:c(t.a),b=t.b<0?-1:c(t.b);n.t.push_back({t.o,a,b});return m[i]=n.t.size()-1;}; n.root=c(root); n.bits=3.6*sz+1.5; ND.push_back(n); return ND.size()-1; }
extern "C" {
double cpu(){ return tb::now(); }
int nodes(){ return ND.size(); }
// the table engine on one question. yes=1: the wanted output is 0 or 1 for a whole example. returns a node, -1 none, -2 silent by its own rule. info: bits, cpu, state
int table(int n,int ns,const int*buf,double tl,int yes,double*info){ using namespace tb; vector<vector<int>> x,y; load(n,ns,buf,x,y); X=x;Y=y;NE=n;NS=ns; TL=tl; inv_=true; tb::yes=yes; double t0=now();
 ar.clear();ix.clear();HB.clear();banned.clear();sr.clear();sr.push_back({0,-1,-1}); srcs={0};set<vector<V>> sb;sb.insert(X); auto tr=[&](S s){sr.push_back(s);int q=sr.size()-1;vector<V> o;for(auto&x:X)o.push_back(lrun(q,x));if(sb.insert(o).second)srcs.push_back(q);else sr.pop_back();}; for(int o=1;o<=12;o++)tr({o,0,0});tr({13,0,0}); vector<int> l1=srcs; for(int a:l1)if(a){for(int o=1;o<=12;o++)tr({o,a,0});tr({13,0,a});tr({13,a,0});tr({14,0,a});tr({14,a,0});}
 Out r=solve(); tb::yes=false; info[0]=r.b; info[1]=now()-t0; info[2]=r.verdict; info[3]=r.joint; if(r.verdict==-1)return -1; if(r.verdict==-2||(r.verdict==-3&&!(yes&&r.gap<=3)))return -2;
 Node q;q.k='T';q.s=r.s;q.bits=r.b; map<int,int> m,ms; q.sr.push_back({0,-1,-1}); for(auto&p:r.f.p){tb::Part z=p;z.q=p.q<0?p.q:cpS(p.q,ms,q);z.w=cpE(p.w,m,ms,q);q.f.p.push_back(z);} for(int e:r.law)q.law.push_back(cpE(e,m,ms,q)); ND.push_back(q); return ND.size()-1; }
// the old list engine. fold=0: list compositions, and the laws that explain only some examples; fold=1: self-reference on the tail
int old(int ns,const int*buf,double tl,int fold,int nx,const int*extra,int maxp,int*pn,unsigned long long*pm,int*prank,double*info,int*hit){ vector<vector<int>> x,y; load(ns,ns,buf,x,y); od::X=x;od::Y=y;od::NE=od::NS=ns; od::EXTRA.clear(); for(int i=0;i<nx;i++)od::EXTRA.push_back(100+extra[i]); od::keepparts=!fold&&maxp>0; double t0=tb::now(); int full=0,am=0;unsigned long long c=0; od::rs=7; od::Res r=od::search(fold,t0+tl,full,c,am); info[0]=0; int k=0;
 if(!fold&&maxp>0){ info[2]=od::allv; for(int e=0;e<ns;e++)hit[e]=od::hits[e]; stable_sort(od::parts.begin(),od::parts.end(),[](const od::Part_&a,const od::Part_&b){return __builtin_popcountll(a.m)>__builtin_popcountll(b.m);}); for(auto&p:od::parts){if(k>=maxp)break;pn[k]=oldnode(p.t,'L',0,p.sz);pm[k]=p.m;prank[k]=p.rank;k++;} } info[3]=k; int id=-1; if(r.t>=0)id=oldnode(r.t,fold?'F':'L',r.base,r.sz); info[1]=tb::now()-t0; return id; }
int join(char k,int a,int b,int c,int o,double bits){ Node n;n.k=k;n.a=a;n.b=b;n.c=c;n.o=o;n.bits=bits;ND.push_back(n);return ND.size()-1; }
double bits(int id){ return ND[id].bits; }
void text(int id,char*o,int n){ string s=say(id);snprintf(o,n,"%s",s.c_str()); }
// run a program on many inputs. out: length (-1 = says nothing) then items
int runs(int id,int n,const int*buf,int*out,int cap){ int u=0; for(int e=0;e<n;e++){int k=*buf++;vector<int> x(buf,buf+k),o;buf+=k; bool g=run(id,x,o); if(!g){out[u++]=-1;continue;} if(u+(int)o.size()+2>cap)return -1; out[u++]=o.size();for(int a:o)out[u++]=a;} return u; }
int lop(int o,int n,const int*x,int*out){ vector<int> a(x,x+n),r=tb::lap(o,a,a); copy(r.begin(),r.end(),out); return r.size(); }
// a program as numbers, so that it can be kept between runs
int pack(int id,char*o,int cap){ Node&n=ND[id]; if(n.a>=0||n.b>=0)return -1; string s; auto w=[&](double v){char b[40];snprintf(b,40,"%.10g ",v);s+=b;}; w(n.k);w(n.o);w(n.bits);w(n.root);w(n.base); w(n.f.p.size());for(auto&p:n.f.p){w(p.k);w(p.q);w(p.w);w(p.c);w(p.dem.size());for(int d:p.dem)w(d);} w(n.law.size());for(int l:n.law)w(l); w(n.ar.size());for(auto&a:n.ar){w(a.k);w(a.a);w(a.b);w(a.o);w(a.u);} w(n.sr.size());for(auto&a:n.sr){w(a.o);w(a.a);w(a.b);} w(n.t.size());for(auto&a:n.t){w(a[0]);w(a[1]);w(a[2]);} s+="|"+n.s; if((int)s.size()+1>cap)return -1; strcpy(o,s.c_str()); return s.size(); }
int unpack(const char*c){ Node n; char*e=(char*)c; auto r=[&](){return strtod(e,&e);}; n.k=(char)r();n.o=r();n.bits=r();n.root=r();n.base=r(); int k=r();for(int i=0;i<k;i++){tb::Part p;p.k=(char)r();p.q=r();p.w=r();p.c=r();int m=r();for(int j=0;j<m;j++)p.dem.push_back(r());n.f.p.push_back(p);} k=r();for(int i=0;i<k;i++)n.law.push_back(r()); k=r();for(int i=0;i<k;i++){tb::N a;a.k=(char)r();a.a=r();a.b=r();a.o=r();a.u=r();n.ar.push_back(a);} k=r();for(int i=0;i<k;i++){tb::S a;a.o=r();a.a=r();a.b=r();n.sr.push_back(a);} k=r();for(int i=0;i<k;i++){int a=r(),b=r(),d=r();n.t.push_back({a,b,d});} n.f.b=0; while(*e&&*e!='|')e++; if(*e)n.s=e+1; ND.push_back(n); return ND.size()-1; }
}
