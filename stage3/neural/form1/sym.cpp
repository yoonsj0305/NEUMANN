// S: the strong symbolic method. No network, no labels. It writes every reading of up to 3 operations over (z, x, r1, r2, r3), z an unknown quantity of value 0-15,
// inverts it on every shown step to the set of values z could have had, and looks for one law of change z' = tab[z][y mod m], m = 1,2,3, that explains all trajectories.
// Second form (invariants): z = C - h(x, y) or C + h(x, y) with an unknown constant C per trajectory, h of up to 3 operations.
// Prior knowledge used, to be given to any other arm: z is an integer 0-15; the change reads the observation modulo 1, 2 or 3; one reading for all trajectories.
#include <bits/stdc++.h>
#include <time.h>
using namespace std;typedef long long I;typedef unsigned short M;static const I CAP=1000000000000LL;
static double cpu(){timespec t;clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t);return t.tv_sec+1e-9*t.tv_nsec;}
static const char*NM[]={"inc","dec","dbl","half","sq","add","sub","mul","div","mod","max","min"};
static inline I ap(int o,I a,I b){if(a<0||b<0)return -1;I v;switch(o){case 0:v=a+1;break;case 1:v=a?a-1:0;break;case 2:v=2*a;break;case 3:v=a>>1;break;case 4:if(a>1000000)return -1;v=a*a;break;case 5:v=a+b;break;case 6:v=a>b?a-b:0;break;case 7:if(a&&b>CAP/a)return -1;v=a*b;break;case 8:if(!b)return -1;v=a/b;break;case 9:if(!b)return -1;v=a%b;break;case 10:v=max(a,b);break;default:v=min(a,b);}return v>CAP?-1:v;}
struct T{int o,a,b,k;};static vector<T> F;                      // terms; o<0: leaf -1 z, -2 x, -3 r1, -4 r2, -5 r3 (second form: -2 x, -3 y)
static I ev(int t,const I*e){const T&f=F[t];if(f.o<0)return e[-1-f.o];I a=ev(f.a,e);if(a<0)return -1;return f.o<5?ap(f.o,a,0):ap(f.o,a,ev(f.b,e));}
static string str(int t){static const char*L[]={"#0","x","r1","r2","r3"};const T&f=F[t];return f.o<0?L[-1-f.o]:f.o<5?string(NM[f.o])+"("+str(f.a)+")":string(NM[f.o])+"("+str(f.a)+","+str(f.b)+")";}
static int NTR,LEN;static vector<vector<I>> Y;                  // all trajectories, the first 64 to learn from, the rest to promote on
static const int N0=3;static int NT_;
struct Mach{int m;M f[16][3];};
// constraint propagation: X possible values per step, f possible successors
static bool prop(vector<M>&X,int nt,int L,Mach&A,bool shift,vector<array<int,2>>*){bool ch=true;while(ch){ch=false;for(int t=0;t<nt;t++)for(int n=0;n+1<L;n++){M&a=X[t*L+n],&b=X[t*L+n+1];int q=Y[t][N0+n]%A.m;M u=0,a2=0;for(int v=0;v<16;v++)if(a>>v&1){M g=A.f[v][q]&b;if(g){a2|=1<<v;u|=g;}}if(a2!=a){a=a2;ch=true;}if(!a)return false;M b2=b&u;if(b2!=b){b=b2;ch=true;}if(!b)return false;if(!(a&(a-1))){int v=__builtin_ctz(a);M g=A.f[v][q]&b;if(g!=A.f[v][q]){A.f[v][q]=g;ch=true;}if(!g)return false;}}}return true;}
static long nodes,NL;static double TEND;
static bool dfs(vector<M>&X,int nt,int L,Mach&A){if(++nodes>NL||cpu()>TEND)return false;if(!prop(X,nt,L,A,false,nullptr))return false;M live=0;for(M x:X)live|=x;
 // the most used undecided change first; prefer values that are already certain
 long use[16][3]={{0}};M sure=0;for(int t=0;t<nt;t++)for(int n=0;n+1<L;n++){M a=X[t*L+n];int q=Y[t][N0+n]%A.m;if(!(a&(a-1)))sure|=a;for(int v=0;v<16;v++)if(a>>v&1)use[v][q]+=a&(a-1)?1:4;}
 int bv=-1,bq=0;double best=1e18;for(int v=0;v<16;v++)for(int q=0;q<A.m;q++)if(use[v][q]&&(A.f[v][q]&(A.f[v][q]-1))){double s=__builtin_popcount(A.f[v][q])-1e-5*use[v][q]-((sure>>v&1)?.5:0);if(s<best){best=s;bv=v;bq=q;}}
 if(bv<0){int bt=-1;for(int t=0;t<nt&&bt<0;t++)if(X[t*L]&(X[t*L]-1))bt=t;return true;}
 vector<int>o;for(int w=0;w<16;w++)if(A.f[bv][bq]>>w&1)o.push_back(w);stable_sort(o.begin(),o.end(),[&](int a,int b){return (sure>>a&1)>(sure>>b&1);});for(int w:o){auto X2=X;Mach B=A;B.f[bv][bq]=1<<w;if(dfs(X2,nt,L,B)){X=X2;A=B;return true;}if(nodes>NL||cpu()>TEND)return false;}return false;}
struct Pr{Mach A;string g;int form;int vals;};
static int tabv(const Mach&A,int v,int q){return __builtin_ctz(A.f[v][q]);}
// gate on 16 unseen trajectories: 10 terms fix the state, 6 are told freely
static bool gate(const Mach&A,int g,int form,int&ans,int&wrong){ans=wrong=0;for(int t=NT_;t<NTR;t++){auto&y=Y[t];set<vector<I>>P;bool any=false;int C0=form?-40:0,C1=form?2000:0;
  auto tryone=[&](int s0,I C){int s=s0;vector<I>v(y.begin(),y.begin()+10);for(int i=N0;i<16;i++){if(i>N0){int q=v[i-1]%A.m;if(!A.f[s][q])return;s=tabv(A,s,q);}
     if(!form){I e[5]={s,i,v[i-1],v[i-2],v[i-3]};I w=ev(g,e);if(i<10){if(w!=y[i])return;}else{if(w<0)return;v.push_back(w);}}
     else{if(i<10){I e[3]={0,i,y[i]};I h=ev(g,e);if(h<0||(form==1?C-h:h-C)!=s)return;}else{I w=-1;for(I c=max(0LL,v[i-1]-40);c<=v[i-1]+40;c++){I e[3]={0,i,c};I h=ev(g,e);if(h>=0&&(form==1?C-h:h-C)==s){w=c;break;}}if(w<0)return;v.push_back(w);}}}
    P.insert(vector<I>(v.begin()+10,v.end()));any=true;};
  for(int s=0;s<16;s++){if(!form)tryone(s,0);else{I e[3]={0,N0,y[N0]};I h=ev(g,e);if(h>=0)tryone(s,form==1?s+h:h-s);}}(void)C0;(void)C1;
  if(!any||P.size()>1)continue;ans++;for(int i=0;i<6;i++)if((*P.begin())[i]!=y[10+i]){wrong++;break;}}
 return wrong==0&&ans*5>=(NTR-NT_)*4;}
int main(int c,char**a){ifstream f(a[1]);double budget=atof(a[2]);TEND=cpu()+budget;f>>NTR>>LEN;Y.assign(NTR,vector<I>(LEN));for(auto&y:Y)for(auto&v:y)f>>v;NT_=64;const int L=16-N0;mt19937 rg(7);
 struct Row{I e[5];I y;};vector<Row>R;for(int t=0;t<NT_;t++)for(int i=N0;i<16;i++)R.push_back({{0,i,Y[t][i-1],Y[t][i-2],Y[t][i-3]},Y[t][i]});vector<int>pk(R.size());iota(pk.begin(),pk.end(),0);shuffle(pk.begin(),pk.end(),rg);const int S=32;
 long tried=0,surv=0,full=0;string noz;
 // ---- first form: readings
 {vector<vector<I>>V;unordered_set<uint64_t>H;vector<int>lo={0};auto put=[&](T t,const vector<I>&w){uint64_t h=1;bool any=false;for(I x:w){h=(h^(uint64_t)x)*0x9E3779B97F4A7C15ull;h^=h>>29;any|=x>=0;}if(!any||!H.insert(h).second)return;F.push_back(t);V.push_back(w);};
  for(int l=0;l<5;l++){vector<I>w;for(int r=0;r<S;r++)for(int z=0;z<16;z++)w.push_back(l?R[pk[r]].e[l]:z);put({-1-l,-1,-1,0},w);}lo.push_back(F.size());
  struct Cd{int o,a,b,k;double info;};vector<Cd>K;auto test=[&](int o,int A_,int B_,int k){tried++;const I*x=V[A_].data(),*y=B_>=0?V[B_].data():nullptr;double inf=0;for(int r=0;r<S;r++){int n=0;I Yv=R[pk[r]].y;for(int z=0;z<16;z++)n+=ap(o,x[r*16+z],y?y[r*16+z]:0)==Yv;if(!n)return;inf+=4-log2(n);}K.push_back({o,A_,B_,k,inf});};
  for(int l=0;l<5;l++){bool ok=true;double inf=0;for(int r=0;r<S&&ok;r++){int n=0;for(int z=0;z<16;z++)n+=V[l][r*16+z]==R[pk[r]].y;ok=n>0;if(n)inf+=4-log2(n);}if(ok)K.push_back({-1,l,-1,0,inf});}
  for(int k=1;k<=3;k++){int e=F.size();vector<I>w(S*16);auto go=[&](int o,int A_,int B_){test(o,A_,B_,k);if(k<3){for(int j=0;j<S*16;j++)w[j]=ap(o,V[A_][j],B_>=0?V[B_][j]:0);put({o,A_,B_,k},w);}};
   for(int i=lo[k-1];i<lo[k];i++)for(int o=0;o<5;o++)go(o,i,-1);for(int s=0;s<k;s++){int t=k-1-s;for(int i=lo[s];i<lo[s+1];i++)for(int j=lo[t];j<lo[t+1];j++)for(int o=5;o<12;o++){if((o==5||o==7||o>=10)&&(s>t||(s==t&&j<i)))continue;go(o,i,j);}}(void)e;lo.push_back(F.size());if(cpu()>TEND)break;}
  stable_sort(K.begin(),K.end(),[](const Cd&x,const Cd&y){return x.k<y.k;});surv=K.size();set<uint64_t>seen;
  for(auto&k:K){if(cpu()>TEND)break;int g;if(k.o<0)g=k.a;else{F.push_back({k.o,k.a,k.b,k.k});g=F.size()-1;}vector<M>X(NT_*L);bool ok=true;double inf=0;uint64_t h=1;for(size_t r=0;r<R.size()&&ok;r++){M m=0;for(int z=0;z<16;z++){I e[5]={z,R[r].e[1],R[r].e[2],R[r].e[3],R[r].e[4]};if(ev(g,e)==R[r].y)m|=1<<z;}ok=m;X[r]=m;h=(h^m)*0x9E3779B97F4A7C15ull;h^=h>>31;if(m)inf+=4-__builtin_popcount(m)*0-log2(__builtin_popcount(m));}
   if(!ok)continue;full++;if(inf==0){printf("NOSTATE %s | cpu %.2f tried %ld\n",str(g).c_str(),cpu(),tried);return 0;}if(!seen.insert(h).second)continue;
   for(int m=1;m<=3;m++){Mach A;A.m=m;M all=0;for(M x:X)all|=x;for(auto&r:A.f)for(M&x:r)x=all;auto X2=X;nodes=0;NL=3000;if(!dfs(X2,NT_,L,A))continue;int an,wr;if(gate(A,g,0,an,wr)){M lv=0;for(M x:X2)lv|=x;printf("FOUND %s | m %d live %d gate %d/%d | cpu %.2f tried %ld fit %ld\n",str(g).c_str(),m,(int)lv,an,NTR-NT_,cpu(),tried,full);for(int v=0;v<16;v++){for(int q=0;q<m;q++)printf("%d ",(lv>>v&1)&&A.f[v][q]&&!(A.f[v][q]&(A.f[v][q]-1))?tabv(A,v,q):-1);printf("\n");}return 0;}}}}
 // ---- second form: an amount that is kept
 {F.clear();vector<vector<I>>V;unordered_set<uint64_t>H;vector<int>lo={0};int n=R.size();auto put=[&](T t,const vector<I>&w){uint64_t h=1;for(I x:w){h=(h^(uint64_t)x)*0x9E3779B97F4A7C15ull;h^=h>>29;}if(!H.insert(h).second)return;F.push_back(t);V.push_back(w);};
  vector<I>wx,wy;for(auto&r:R){wx.push_back(r.e[1]);wy.push_back(r.y);}put({-2,-1,-1,0},wx);put({-3,-1,-1,0},wy);lo.push_back(F.size());for(int k=1;k<=3;k++){vector<I>w(n);auto go=[&](int o,int A_,int B_){for(int j=0;j<n;j++)w[j]=ap(o,V[A_][j],B_>=0?V[B_][j]:0);put({o,A_,B_,k},w);};for(int i=lo[k-1];i<lo[k];i++)for(int o=0;o<5;o++)go(o,i,-1);for(int s=0;s<k;s++){int t=k-1-s;for(int i=lo[s];i<lo[s+1];i++)for(int j=lo[t];j<lo[t+1];j++)for(int o=5;o<12;o++)go(o,i,j);}lo.push_back(F.size());if(cpu()>TEND)break;}
  for(int g=0;g<(int)F.size()&&cpu()<TEND;g++){bool ok=true;int mv=0;vector<I>mn(NT_,1LL<<60),mx(NT_,-1);for(int t=0;t<NT_&&ok;t++){for(int i=0;i<L;i++){I h=V[g][t*L+i];if(h<0)ok=false;mn[t]=min(mn[t],h);mx[t]=max(mx[t],h);}if(mx[t]-mn[t]>9)ok=false;mv+=mx[t]>mn[t]+1;}if(!ok||mv<NT_/2)continue;full++;
   for(int form=1;form<=2;form++)for(int m=1;m<=3;m++){int W=0;for(int t=0;t<NT_;t++)W=max(W,(int)(mx[t]-mn[t]));  // values 0..W, the constant chosen so that the lowest value ever is 0
     Mach A;A.m=m;M all=(1<<(W+1))-1;for(auto&r:A.f)for(M&x:r)x=all;vector<M>X(NT_*L);for(int t=0;t<NT_;t++){int fr=W-(mx[t]-mn[t]);for(int i=0;i<L;i++){int z0=form==1?mx[t]-V[g][t*L+i]:V[g][t*L+i]-mn[t];M x=0;for(int d=0;d<=fr;d++)x|=1<<(z0+d);X[t*L+i]=x;}}
     nodes=0;NL=3000;if(!dfs(X,NT_,L,A))continue;int an,wr;if(gate(A,g,form,an,wr)){M lv=0;for(M x:X)lv|=x;string s=str(g);for(size_t p;(p=s.find("r1"))!=string::npos;)s.replace(p,2,"y");printf("FOUND %s %s kept | m %d live %d gate %d/%d | cpu %.2f tried %ld fit %ld\n",form==1?"z +":"z -",s.c_str(),m,(int)lv,an,NTR-NT_,cpu(),tried,full);for(int v=0;v<16;v++){for(int q=0;q<m;q++)printf("%d ",(lv>>v&1)&&A.f[v][q]&&!(A.f[v][q]&(A.f[v][q]-1))?tabv(A,v,q):-1);printf("\n");}return 0;}}}}
 printf("NONE | cpu %.2f tried %ld survived %ld fit all %ld\n",cpu(),tried,surv,full);}
