// true relations between problems: y_j (on one of its difference layers) = z-part o u, z-part = z, one unary of z or z with one own leaf (z: column of another problem or its differences),
// u = any own term of at most 2 operations; the relation must hold on 22 points of the 30 known terms. Evaluator side only.
#include <bits/stdc++.h>
using namespace std; typedef double D; const int P=22; const D B=1e15; typedef array<D,P> V;
struct Pr{string id,s; int off; vector<D> v;};
static inline uint64_t H(const V&a){uint64_t h=1469598103934665603ull; for(int i=0;i<P;i++){h^=(uint64_t)(int64_t)a[i]; h*=1099511628211ull; h^=h>>29;} return h;}
static bool ok(const V&a){for(D x:a) if(!(x>=0&&x<=B)) return false; return true;}
static bool un(int o,const V&a,V&w){for(int i=0;i<P;i++){D x=a[i]; w[i]=o==0?x+1:o==1?max(x-1,0.0):o==2?2*x:o==3?floor(x/2):x*x; if(w[i]>B) return false;} return true;}
static bool bi(int o,const V&a,const V&b,V&w){for(int i=0;i<P;i++){D x=a[i],y=b[i]; if(o==3||o==4){if(y==0) return false;} w[i]=o==0?x+y:o==1?max(x-y,0.0):o==2?x*y:o==3?floor(x/y):o==4?x-floor(x/y)*y:o==5?max(x,y):min(x,y); if(w[i]>B) return false;} return true;}
static vector<vector<D>> layers(const vector<D>&v){vector<vector<D>> L{v}; for(int k=0;k<2;k++){auto&q=L.back(); vector<D> d; bool neg=false; for(size_t i=1;i<q.size();i++){d.push_back(q[i]-q[i-1]); neg|=d.back()<0;} if(neg) break; L.push_back(d);} return L;}
int main(int c,char**a){ int part=atoi(a[1]),parts=atoi(a[2]); set<string> open; {ifstream f("open.txt"); string s; while(f>>s) open.insert(s);} ifstream f("problems.txt"); int n; f>>n; vector<Pr> p(n); for(auto&q:p){f>>q.id>>q.s>>q.off; q.v.resize(30); for(auto&x:q.v) f>>x;}
 vector<vector<vector<D>>> L(n); for(int i=0;i<n;i++) L[i]=layers(p[i].v);
 ofstream o("edges_"+to_string(part)+".txt"); int cnt=0;
 for(int j=0;j<n;j++){ if(!open.count(p[j].id)||cnt++%parts!=part) continue;
  for(size_t l=0;l<L[j].size();l++){ auto&y=L[j][l]; int o0=p[j].off+l; // value index i <-> n=o0+i ; points n = off+5..off+26
   auto at=[&](int lag){V w; for(int i=0;i<P;i++) w[i]=y[p[j].off+5+i-lag-o0]; return w;}; V Y=at(0),x; for(int i=0;i<P;i++) x[i]=p[j].off+5+i; vector<V> lv[3]; unordered_map<uint64_t,int> S; vector<V> leaves{x,at(1),at(2),at(3)};
   auto put=[&](const V&w,int k){ if(S.emplace(H(w),k).second) lv[k].push_back(w);}; for(auto&q:leaves) put(q,0); V w;
   for(int k=1;k<=2;k++){ for(size_t i=0;i<lv[k-1].size();i++) for(int u=0;u<5;u++) if(un(u,lv[k-1][i],w)) put(w,k); for(int e=0;e<k;e++) for(size_t i=0;i<lv[e].size();i++) for(size_t m=0;m<lv[k-1-e].size();m++) for(int b=0;b<7;b++) if(bi(b,lv[e][i],lv[k-1-e][m],w)) put(w,k); }
   for(int i=0;i<n;i++){ if(i==j) continue; int best=99; for(size_t m=0;m<L[i].size();m++){ int z0=p[i].off+m; int s=p[j].off+5-z0; if(s<0||s+P>(int)L[i][m].size()) continue; V z; for(int q=0;q<P;q++) z[q]=L[i][m][s+q];
      if(S.count(H(z))) continue;             // the column says nothing the problem cannot write itself
      vector<pair<V,int>> Z{{z,0}}; for(int u=0;u<5;u++) if(un(u,z,w)) Z.push_back({w,1}); for(auto&q:leaves) for(int b=0;b<7;b++){ if(bi(b,z,q,w)) Z.push_back({w,1}); if((b==1||b==3||b==4)&&bi(b,q,z,w)) Z.push_back({w,1}); }
      for(auto&[q,k]:Z){ if(k&&S.count(H(q))) continue;   /* the column drops out: the problem can write this part itself */ if(q==Y){best=min(best,k); continue;} V r; auto look=[&](){ if(!ok(r)) return; auto it=S.find(H(r)); if(it!=S.end()) best=min(best,k+1+it->second); };
        for(int e=0;e<P;e++) r[e]=Y[e]-q[e]; look(); for(int e=0;e<P;e++) r[e]=q[e]-Y[e]; look(); for(int e=0;e<P;e++) r[e]=Y[e]+q[e]; { // y = u - z-part must not clip
          look(); }
        bool d=true; for(int e=0;e<P&&d;e++) d=q[e]>0&&fmod(Y[e],q[e])==0; if(d){for(int e=0;e<P;e++) r[e]=Y[e]/q[e]; look();} } }
     if(best<99) o<<p[i].id<<" "<<p[j].id<<" "<<l<<" "<<best<<"\n"; } } } }
