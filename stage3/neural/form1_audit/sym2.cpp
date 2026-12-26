// Strong symbolic baseline S of FORM_DESIGN section 8 (a): no network. It writes every reading of at most 3 operations over x r1 r2 r3, the hidden value s and its predecessor p,
// keeps those for which some hidden value explains every observation of the 64 learning runs, and then looks for a law of change s' = tab[s][y mod m] (m = 1,2,3) that carries all runs.
// Given to it: hidden values are 0..7, a law of change of that shape. It is never told the kind, the number of states, or that a state exists: a reading without s that fits ends the search.
// input: 80 lines of 16 terms. stdout: the first law, shortest reading first, that passes the promotion gate (runs 65-80: from 10 terms tell the next 6, no error, >= 80% told)
#include <bits/stdc++.h>
using namespace std; typedef long long I; const I BAD=-1; const int V=8; static double cpu(){return clock()/(double)CLOCKS_PER_SEC;}
static inline I ap(int o,I x,I y){if(x<0||y<0)return BAD;I v;switch(o){case 0:v=x+1;break;case 1:v=x?x-1:0;break;case 2:v=2*x;break;case 3:v=x>>1;break;case 4:if(x>1000000)return BAD;v=x*x;break;case 5:v=x+y;break;case 6:v=x>y?x-y:0;break;case 7:if(x&&y>1000000000000LL/x)return BAD;v=x*y;break;case 8:if(!y)return BAD;v=x/y;break;case 9:if(!y)return BAD;v=x%y;break;case 10:v=max(x,y);break;default:v=min(x,y);}return v>1000000000000LL?BAD:v;}
const char*ON[]={"inc","dec","dbl","half","sq","add","sub","mul","div","mod","max","min"};const char*LN[]={"x","r1","r2","r3","s","p"};
struct T{int o,a,b,k;};vector<T>B;const int NP=8,LEN=NP*64;vector<vector<int>>dummy;vector<I>val;                      // values on NP probe steps for all (p,s)
int Y[80][16];struct St{int t,i;};vector<St>pr;
static string str(int i){auto&t=B[i];if(t.o<0)return LN[-1-t.o];return string("(")+ON[t.o]+" "+str(t.a)+(t.b>=0?" "+str(t.b):"")+")";}
static I ev(int i,const I*e){auto&t=B[i];if(t.o<0)return e[-1-t.o];I x=ev(t.a,e);if(x<0)return BAD;return ap(t.o,x,t.b>=0?ev(t.b,e):0);}
static void env(int t,int i,I*e){e[0]=i;e[1]=Y[t][i-1];e[2]=Y[t][i-2];e[3]=Y[t][i-3];}
typedef uint64_t M;static vector<M>mk;static double tend;static long nodes;static int m_;static int tab[V][3];
struct Rd{int id,k;double amb;vector<M>m;bool s,p;};
static bool run(int t);static int cur;static const vector<M>*A;
static bool go(int t,int i,int p){ // state of term i-1 is p; read term i
 if(i==16)return run(t+1);if(++nodes%4096==0&&cpu()>tend)return false;int q=Y[t][i-1]%m_;M w=(*A)[t*13+i-3]>>(8*p)&255;if(tab[p][q]>=0)return w>>tab[p][q]&1&&go(t,i+1,tab[p][q]);
 for(int s=0;s<V;s++)if(w>>s&1){tab[p][q]=s;if(go(t,i+1,s))return true;tab[p][q]=-1;if(nodes>3000000||cpu()>tend)return false;}return false;}
static bool run(int t){if(t==64)return true;for(int p=0;p<V;p++){if(go(t,3,p))return true;if(nodes>3000000||cpu()>tend)return false;}return false;}
int main(int c,char**a){double lim=atof(a[1]);for(auto&r:Y)for(int&x:r)if(scanf("%d",&x)!=1)return 1;mt19937 g(1);for(int i=0;i<NP;i++)pr.push_back({(int)(g()%64),3+(int)(g()%13)});tend=lim;
 unordered_set<uint64_t>seen;vector<I>w(LEN);auto hsh=[&](){uint64_t h=7;for(I v:w){h=(h^(uint64_t)v)*0x9E3779B97F4A7C15ull;h^=h>>31;}return h;};vector<Rd>keep;long tried=0;set<vector<M>>uni;
 auto full=[&](int id,int k){Rd r;r.id=id;r.k=k;r.m.resize(64*13);double am=0;M all=~0ull;bool dep=false;for(int t=0;t<64;t++)for(int i=3;i<16;i++){I e[6];env(t,i,e);M z=0;for(int p=0;p<V;p++)for(int s=0;s<V;s++){e[4]=s;e[5]=p;if(ev(id,e)==Y[t][i])z|=1ull<<(8*p+s);}if(!z)return;r.m[t*13+i-3]=z;am+=__builtin_popcountll(z)/64.;dep|=z!=all;}
  if(!uni.insert(r.m).second)return;r.amb=am/(64*13);r.s=dep;keep.push_back(r);};
 auto fits=[&](){for(int j=0;j<NP;j++){bool ok=false;I y=Y[pr[j].t][pr[j].i];const I*z=&w[j*64];for(int q=0;q<64&&!ok;q++)ok=z[q]==y;if(!ok)return false;}return true;};
 auto add=[&](T t,bool store){tried++;if(store){uint64_t h=hsh();if(!seen.insert(h).second)return;}bool f=fits();if(!store&&!f)return;B.push_back(t);if(store)val.insert(val.end(),w.begin(),w.end());if(f)full(B.size()-1,t.k);if(!store)if(keep.empty()||keep.back().id!=(int)B.size()-1)B.pop_back();};
 for(int l=0;l<6;l++){for(int j=0;j<NP;j++){I e[6];env(pr[j].t,pr[j].i,e);for(int p=0;p<V;p++)for(int s=0;s<V;s++){e[4]=s;e[5]=p;w[j*64+8*p+s]=e[l];}}add({-1-l,-1,-1,0},true);}
 vector<int>st={0,(int)B.size()};double tE=0;
 for(int k=1;k<=3;k++){bool store=k<3;auto un=[&](int i){for(int o=0;o<5;o++){const I*x=&val[(size_t)i*LEN];bool any=false;for(int q=0;q<LEN;q++){w[q]=ap(o,x[q],0);any|=w[q]>=0;}if(any)add({o,i,-1,k},store);}};
  auto bi=[&](int i,int j){for(int o=5;o<12;o++){bool com=o==5||o==7||o>9;if(com&&i<j)continue;const I*x=&val[(size_t)i*LEN],*y=&val[(size_t)j*LEN];
    if(!store){bool ok=true;for(int s=0;s<NP&&ok;s++){I t=Y[pr[s].t][pr[s].i];ok=false;for(int q=s*64;q<s*64+64&&!ok;q++)ok=ap(o,x[q],y[q])==t;}tried++;if(!ok)continue;}
    bool any=false;for(int q=0;q<LEN;q++){w[q]=ap(o,x[q],y[q]);any|=w[q]>=0;}if(any)add({o,i,j,k},store);}};
  for(int i=st[k-1];i<st[k];i++)un(i);for(int u=0;u<k;u++){int v=k-1-u;for(int i=st[u];i<st[u+1];i++)for(int j=st[v];j<st[v+1];j++)bi(i,j);if(cpu()>lim*.7)break;}
  if(store)st.push_back(B.size());}
 tE=cpu();stable_sort(keep.begin(),keep.end(),[](const Rd&x,const Rd&y){return make_tuple(x.s,x.k,x.amb)<make_tuple(y.s,y.k,y.amb);});int nl=0,ng=0,cut=0;
 for(auto&r:keep){if(cpu()>lim)break;if(!r.s){printf("{\"found\":\"no state\",\"reading\":\"%s\",\"cpu\":%.2f}\n",str(r.id).c_str(),cpu());return 0;}
  for(m_=1;m_<=3;m_++){memset(tab,-1,sizeof tab);nodes=0;tend=min(lim,cpu()+6);A=&r.m;if(!run(0)){cut+=nodes>3000000||cpu()>tend;continue;}nl++;int told=0,wrong=0;
   for(int t=64;t<80;t++){vector<pair<int,int>>C;for(int p=0;p<V;p++)C.push_back({p,p});for(int i=3;i<10;i++){vector<pair<int,int>>D;I e[6];env(t,i,e);for(auto[z,p]:C){int s=tab[p][Y[t][i-1]%m_];if(s<0)continue;e[4]=s;e[5]=p;if(ev(r.id,e)==Y[t][i])D.push_back({z,s});}sort(D.begin(),D.end());D.erase(unique(D.begin(),D.end(),[](auto&a,auto&b){return a.second==b.second;}),D.end());C=D;}
    set<int>S;for(auto&z:C)S.insert(z.second);vector<vector<I>>F;for(int s0:S){vector<I>v(Y[t],Y[t]+10),o;int p=s0;for(int i=10;i<16;i++){int s=v[i-1]<0?-1:tab[p][v[i-1]%m_];if(s<0){o.resize(6,BAD);break;}I e[6]={i,v[i-1],v[i-2],v[i-3],s,p};I q=ev(r.id,e);v.push_back(q);o.push_back(q);if(q<0){o.resize(6,BAD);break;}p=s;}F.push_back(o);}
    for(int j=0;j<6;j++){bool same=!F.empty();for(auto&f:F)same&=equal(f.begin(),f.begin()+j+1,F[0].begin())&&f[j]>=0;if(same){told++;wrong+=F[0][j]!=Y[t][10+j];}}}
   if(wrong||told<.8*96){ng++;continue;}printf("{\"found\":\"law\",\"reading\":\"%s\",\"ops\":%d,\"m\":%d,\"tab\":[",str(r.id).c_str(),r.k,m_);for(int s=0;s<V;s++){printf("%s[",s?",":"");for(int q=0;q<m_;q++)printf("%s%d",q?",":"",tab[s][q]);printf("]");}printf("],\"told\":%d,\"enumeration cpu\":%.2f,\"cpu\":%.2f,\"readings written\":%ld,\"readings left\":%zu,\"laws that carry the learning runs\":%d,\"stopped by the gate\":%d,\"cut\":%d}\n",told,tE,cpu(),tried,keep.size(),nl,ng,cut);return 0;}}
 printf("{\"found\":\"nothing\",\"enumeration cpu\":%.2f,\"cpu\":%.2f,\"readings written\":%ld,\"readings left\":%zu,\"laws that carry the learning runs\":%d,\"stopped by the gate\":%d,\"cut\":%d}\n",tE,cpu(),tried,keep.size(),nl,ng,cut);}
