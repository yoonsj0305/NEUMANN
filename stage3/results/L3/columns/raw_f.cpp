// used data: does the raw observation (16 shown terms) of ANOTHER problem, read at a shrinking address, close a failed problem?  y(x) = R(A(s(x)), one or two of x, r1, r2, own Y(half x)), R <= 2 operations; every address must stay inside the 16 shown terms of A
#include <bits/stdc++.h>
using namespace std; typedef long long ll; typedef __int128 L; const ll M=1000000000000000LL;
struct T{string id;ll off;int r,a;ll v[30];};
static inline ll bi(int o,ll a,ll b){if(a<0||b<0)return -1;L r;switch(o){case 0:r=(L)a+b;break;case 1:r=a>b?a-b:0;break;case 2:r=b>a?b-a:0;break;case 3:r=(L)a*b;break;case 4:if(!b)return -1;r=a/b;break;case 5:if(!b)return -1;r=a%b;break;case 6:r=max(a,b);break;default:r=min(a,b);}return r>M?-1:(ll)r;}
static inline ll un(int o,ll a){if(a<0)return -1;if(!o)return a;if(o==1)return a+1;if(o==2)return a?a-1:0;if(o==3)return 2*a;if(o==4)return a/2;L r=(L)a*a;return r>M?-1:(ll)r;}
const char*Bn[]={"add","sub","rsub","mul","div","mod","max","min"},*Un[]={"","inc","dec","dbl","half","sq"},*lfn[]={"x","r1","r2","own(x/2)"};
int main(int c,char**v){ ifstream g("targets.txt"); int m; g>>m; vector<T> t(m); for(auto&q:t){g>>q.id>>q.off>>q.r>>q.a;for(auto&z:q.v)g>>z;}
 set<string> want; {ifstream w(v[1]); string z; while(w>>z) want.insert(z);} bool self=c>2; int part=0,of=1; // shrinking addresses: (x+a)/2, (x+a)/3, isqrt-like are left out
 vector<pair<int,int>> S; for(int d=2;d<=4;d++) for(int a=-3;a<=3;a++) S.push_back({d,a});
 for(int i=0;i<m;i++) if(want.count(t[i].id)){ T&q=t[i]; int s=3; bool bad=false; for(int j=0;j<16;j++) if(q.v[j]<0) bad=true; set<ll> dv(q.v+s,q.v+16); if(bad||dv.size()<5) continue;
  ll lf[4][30]; for(int j=s;j<30;j++){lf[0][j]=q.off+j;lf[1][j]=q.v[j-1];lf[2][j]=q.v[j-2];ll h=(q.off+j)/2-q.off;lf[3][j]=h>=0&&h<16?q.v[h]:-1;}
  for(int k=0;k<m;k++) if(self?k==i:k!=i) for(auto&sa:S) { T&A=t[k]; ll z[30]; bool ok=true; for(int j=s;j<30&&ok;j++){ll p=(q.off+j+sa.second); if(p<0){ok=false;break;} p=p/sa.first-A.off; if(p<0||p>15){ok=false;break;} z[j]=A.v[p]; if(self&&A.off+p>=q.off+j) ok=false; if(z[j]<0) ok=false;} if(!ok) continue; set<ll> dz(z+s,z+16); if(dz.size()<4) continue;
   auto good=[&](auto fn,const string&nm,int size){ for(int j=s;j<16;j++) if(fn(j)!=q.v[j]) return; { bool idle=true; ll keep[30]; copy(z,z+30,keep); for(ll add:{1LL,7LL}) { for(int j=s;j<16;j++) z[j]=keep[j]+add; for(int j=s;j<16;j++) if(fn(j)!=q.v[j]) idle=false; if(!idle) break; } copy(keep,keep+30,z); if(idle) return; } bool r=true; for(int j=16;j<30;j++) if(fn(j)!=q.v[j]) r=false; printf("%s %d %s %d%d at (x%+d)/%d size %d %s %s\n",q.id.c_str(),q.a,A.id.c_str(),A.r,A.a,sa.second,sa.first,size,nm.c_str(),r?"RIGHT":"wrong"); };
   for(int u=0;u<6;u++) good([&](int j){return un(u,z[j]);},string(Un[u])+"(A)",u>0);
   for(int o=0;o<8;o++) for(int b=0;b<4;b++){ ll w0=bi(o,z[s],lf[b][s]),w1=bi(o,z[s+1],lf[b][s+1]); if(w0<0||w1<0) continue; for(int u=0;u<6;u++) if(un(u,w0)==q.v[s]&&un(u,w1)==q.v[s+1]) good([&](int j){return un(u,bi(o,z[j],lf[b][j]));},string(Un[u])+"("+Bn[o]+"(A,"+lfn[b]+"))",1+(u>0));
     for(int o2=0;o2<8;o2++) for(int d=0;d<4;d++) if(bi(o2,w0,lf[d][s])==q.v[s]&&bi(o2,w1,lf[d][s+1])==q.v[s+1]) good([&](int j){return bi(o2,bi(o,z[j],lf[b][j]),lf[d][j]);},string(Bn[o2])+"("+Bn[o]+"(A,"+lfn[b]+"),"+lfn[d]+")",2); }
   for(int u=1;u<6;u++) for(int o=0;o<8;o++) for(int b=0;b<4;b++) if(bi(o,un(u,z[s]),lf[b][s])==q.v[s]) good([&](int j){return bi(o,un(u,z[j]),lf[b][j]);},string(Bn[o])+"("+Un[u]+"(A),"+lfn[b]+")",2);
  } }
}
