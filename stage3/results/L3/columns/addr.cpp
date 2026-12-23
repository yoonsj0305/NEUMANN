// readings at computed addresses, on used external problems: which problems the engine left unsolved are explained on 16 shown terms, and are the 14 judged terms then right?
#include <bits/stdc++.h>
using namespace std; typedef long long ll; typedef __int128 L; const ll M=1000000000000000LL;
struct K{string id;ll off;vector<ll>v;}; struct T{string id;ll off;int r,a;ll v[30];};
const char*Un[]={"","inc","dec","dbl","half","sq"},*Bn[]={"add","sub","rsub","mul","div","rdiv","mod","rmod","max","min"};
ll un(int o,ll a){if(a<0)return -1;L r=a;if(o==1)r=a+1;if(o==2)r=a?a-1:0;if(o==3)r=(L)2*a;if(o==4)r=a/2;if(o==5)r=(L)a*a;return r>M?-1:(ll)r;}
ll bi(int o,ll a,ll b){if(a<0||b<0)return -1;L r=0;switch(o){case 0:r=(L)a+b;break;case 1:r=a>b?a-b:0;break;case 2:r=b>a?b-a:0;break;case 3:r=(L)a*b;break;case 4:if(!b)return -1;r=a/b;break;case 5:if(!a)return -1;r=b/a;break;case 6:if(!b)return -1;r=a%b;break;case 7:if(!a)return -1;r=b%a;break;case 8:r=max(a,b);break;default:r=min(a,b);}return r>M?-1:(ll)r;}
// address terms over x of at most 2 operations (one leaf) and x op x' forms
int NA; string an[4000]; vector<array<int,4>> AT; ll addr(int k,ll x){auto&a=AT[k]; ll u=un(a[0],x),w=un(a[1],x); if(a[2]<0) return un(a[1],un(a[0],x)); return un(a[3],bi(a[2],u,w));}
int main(int c,char**v){ ifstream f("known.txt"),g("targets.txt"); int n; f>>n; vector<K> k(n); for(auto&q:k){int m;f>>q.id>>q.off>>m;q.v.resize(m);for(auto&z:q.v)f>>z;} int m; g>>m; vector<T> t(m); for(auto&q:t){g>>q.id>>q.off>>q.r>>q.a;for(auto&z:q.v)g>>z;}
 // distinct address functions by value on 1..60
 set<vector<ll>> seen; auto tryadd=[&](array<int,4> a,string s){AT.push_back(a); vector<ll> w; for(ll x=1;x<=40;x++) w.push_back(addr(AT.size()-1,x)); bool bad=count(w.begin()+4,w.end(),-1)>0; if(bad||seen.count(w)){AT.pop_back();return;} seen.insert(w); an[AT.size()-1]=s;};
 for(int a=0;a<6;a++) for(int b=0;b<6;b++) tryadd({a,b,-1,0},string(Un[b])+"("+Un[a]+"(x))");
 for(int a=0;a<6;a++) for(int b=0;b<6;b++) for(int o=0;o<10;o++) for(int d=0;d<6;d++) if((a>0)+(b>0)+1+(d>0)<=3) tryadd({a,b,o,d},string(Un[d])+"("+Bn[o]+"("+Un[a]+"x,"+Un[b]+"x))");
 fprintf(stderr,"addresses %zu\n",AT.size());
 auto rd=[&](K&q,ll i){i-=q.off; return i<0||i>=(ll)q.v.size()?-1:q.v[i];};
 struct R{int ok=0,bad=0;string how;}; map<string,array<R,8>> res; const char*kind[]={"self at computed address","known law at a computed address","known law applied to own last value","inverse: known law of y is known","counting function of a known law"};
 auto note=[&](T&q,int kd,const string&h,bool ok){auto&r=res[q.id][kd]; if(r.how.empty()){r.how=h;} (ok?r.ok:r.bad)++;};
 // y and its first difference as targets
 for(auto&q:t){ if(q.r) continue; 
  for(int df=0;df<2;df++){ ll y[30]; for(int j=0;j<30;j++) y[j]=df?(j?((q.v[j]<0||q.v[j-1]<0||q.v[j]<q.v[j-1])?-2:q.v[j]-q.v[j-1]):-2):q.v[j]; int s=3; bool bad=false; for(int j=s;j<16;j++) if(y[j]<0) bad=true; if(bad) continue; set<ll> dv(y+s,y+16); if(dv.size()<4) continue;
   string pre=df?"r1 + ":""; 
   // A1: y(x)=R( Y(s(x)), leaf ) , R <=2 ops, s(x)<x
   for(size_t a=0;a<AT.size();a++){ ll z[30]; bool ok=true; bool far=false; for(int j=s;j<30&&ok;j++){ll x=q.off+j,p=addr(a,x); if(p>=x||p<q.off){ok=false;break;} if(x-p>3) far=true; z[j]=q.v[p-q.off];} if(!ok||!far) continue;
     ll lf[4][30]; for(int j=s;j<30;j++){lf[0][j]=q.off+j;lf[1][j]=q.v[j-1];lf[2][j]=z[j];lf[3][j]=(q.off+j)%2;}
     for(int o1=0;o1<6;o1++) { auto test=[&](auto fn,const string&nm){ for(int j=s;j<16;j++) if(fn(j)!=y[j]) return; bool r=true; for(int j=16;j<30;j++) if(fn(j)!=y[j]) r=false; note(q,0,pre+nm+" at "+an[a],r);};
       test([&](int j){return un(o1,z[j]);},string(Un[o1])+"(Y)");
       for(int b=0;b<4;b++) for(int o=0;o<10;o++){ test([&](int j){return un(o1,bi(o,z[j],lf[b][j]));},string(Un[o1])+"("+Bn[o]+"(Y,"+to_string(b)+"))"); if(o1){test([&](int j){return bi(o,un(o1,z[j]),lf[b][j]);},string(Bn[o])+"("+Un[o1]+"Y,"+to_string(b)+")");}
        if(!o1) for(int b2=0;b2<4;b2++) for(int o2=0;o2<10;o2++) test([&](int j){return bi(o2,bi(o,z[j],lf[b][j]),lf[b2][j]);},string(Bn[o2])+"("+Bn[o]+"(Y,"+to_string(b)+"),"+to_string(b2)+")"); } } }
   // A2, A3
   for(auto&K_:k){ if(K_.id==q.id) continue; for(size_t a=0;a<AT.size();a++) for(int o1=0;o1<8;o1++){ int j; auto fn=[&](int j){ll w=rd(K_,addr(a,q.off+j)); return o1<6?un(o1,w):bi(o1==6?0:1,w,q.off+j);}; for(j=s;j<16;j++) if(fn(j)!=y[j]) break; if(j==16){bool r=true; for(;j<30;j++) if(fn(j)!=y[j]) r=false; note(q,1,pre+K_.id+" at "+an[a],r);} }
     for(int a=0;a<8;a++) for(int o1=0;o1<4;o1++){ int j; auto fn=[&](int j){ll p=q.v[j-1],x=q.off+j; p=a<6?un(a,p):a==6?bi(0,p,x):bi(1,p,x); return un(o1,rd(K_,p));}; for(j=s;j<16;j++) if(fn(j)!=y[j]) break; if(j==16){bool r=true; for(;j<30;j++) if(fn(j)!=y[j]) r=false; note(q,2,pre+K_.id+" of own last value",r);} }
     if(!df){ // counting function  #{m: K(m)<=x+d}
      bool mono=true; for(size_t i=1;i<K_.v.size();i++) if(K_.v[i]>=0&&K_.v[i]<K_.v[i-1]) mono=false; if(mono&&(K_.v.back()<0||K_.v.back()>=q.off+31)){ for(int d=-1;d<2;d++) for(int e=-2;e<3;e++){ auto fn=[&](int j){ll x=q.off+j+d; ll cn=0; for(ll z:K_.v){if(z<0||z>x)break;cn++;} return cn+e;}; int j; for(j=s;j<16;j++) if(fn(j)!=y[j]) break; if(j==16){bool r=true; for(;j<30;j++) if(fn(j)!=y[j]) r=false; note(q,4,"count of "+K_.id,r);} } }
     } }
  } }
 // inverse: K(y(n)) = L(n) known, y not reachable directly
 { map<vector<ll>,pair<int,int>> H; for(int i=0;i<n;i++) for(int sft=0;sft<4;sft++){ vector<ll> w; for(int j=3;j<16;j++){ size_t p=j+sft; w.push_back(p<k[i].v.size()?k[i].v[p]:-1);} if(!count(w.begin(),w.end(),-1)&&set<ll>(w.begin(),w.end()).size()>5) H.emplace(w,make_pair(i,sft)); }
   for(ll d=-3;d<=3;d++) for(int o=0;o<6;o++) for(ll off=0;off<4;off++){ vector<ll> w; for(int j=3;j<16;j++) w.push_back(un(o,off+j)+d); H.emplace(w,make_pair(-1-o,(int)(off*10+d))); }
   for(auto&q:t){ if(q.r) continue; bool inc=true; for(int j=4;j<30;j++) if(q.v[j]<0||q.v[j]<q.v[j-1]) inc=false; if(!inc) continue; for(auto&K_:k){ vector<ll> w; for(int j=3;j<16;j++){ll z=rd(K_,q.v[j]); if(z<0)break; w.push_back(z);} if(w.size()<13||set<ll>(w.begin(),w.end()).size()<6) continue; auto it=H.find(w); if(it==H.end()) continue; int i=it->second.first,sf=it->second.second; bool r=true; int cnt=0; if(i>=0) for(int j=16;j<30;j++){ll z=rd(K_,q.v[j]); size_t p=j+sf; if(z<0||p>=k[i].v.size()) break; cnt++; if(z!=k[i].v[p]) r=false;} note(q,3,K_.id+" of y is "+(i>=0?k[i].id:"x-term"),r); } } }
 int tot[5]={},ok[5]={},nw[5]={}; for(auto&p:res) { T*q=0; for(auto&z:t) if(z.id==p.first) q=&z; for(int d=0;d<5;d++) if(p.second[d].ok+p.second[d].bad){tot[d]++; bool o=p.second[d].ok>0; ok[d]+=o; nw[d]+=o&&!q->a; if(o) printf("%d %s %s right %d wrong %d%s\n",d,p.first.c_str(),p.second[d].how.c_str(),p.second[d].ok,p.second[d].bad,q->a?" (solved by some arm)":"");} }
 for(int d=0;d<5;d++) fprintf(stderr,"%s: problems with a match on the shown terms %d, some match right on the judged %d, of these never solved by any arm %d\n",kind[d],tot[d],ok[d],nw[d]);
}
