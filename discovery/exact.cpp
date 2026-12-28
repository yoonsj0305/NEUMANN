// The exact side of the prototype: laws as short expressions with numbers in them. It grows expressions, fits every number inside (Levenberg-Marquardt), keeps for each length the ones that fit best,
// and tests them on rows it was not fitted to. Operations formed by NEUMANN itself (concepts) stand in the same table as sin or exp.
// g++ -O3 -march=native -ffast-math -std=c++17 -shared -fPIC exact.cpp -o exact.so
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <ctime>
#include <vector>
#include <string>
#include <random>
#include <algorithm>
#include <map>
#include <set>
using namespace std; typedef double R; typedef vector<R> V;
bool finite_bits(R v){uint64_t b;memcpy(&b,&v,8);return ((b>>52)&2047)!=2047;}

double cpu(){timespec t;clock_gettime(CLOCK_THREAD_CPUTIME_ID,&t);return t.tv_sec+t.tv_nsec*1e-9;}
enum{C_,V_,ADD,MUL,DIV_,SQ=10,CUBE,SQRT,EXP,LOG,SIN,COS,TANH,ABS,INV,CON=30}; const char*NM[]={"sq","cube","sqrt","exp","log","sin","cos","tanh","abs","inv"};
struct Tk{int o;R v;}; typedef vector<Tk> E; // postfix; for V_ v is the variable, for C_ the number
struct Concept{R lo,h;V y,d;string name;}; vector<Concept> CC; // a learned curve on an even grid, with slopes; straight beyond its ends
static const int MP=48,ST=24; struct Ws{int N;vector<V> s,D;V t;Ws():N(0){}void size(int n){N=n;s.assign(ST,V(n));D.assign(MP+1,V(n));t.assign(n,0);}};
int npar(const E&e){int n=0;for(auto&t:e)n+=t.o==C_;return n;} int start(const E&e,int i){int need=1;while(true){int a=e[i].o<=V_?0:e[i].o<SQ?2:1;need+=a-1;if(!need)return i;i--;}}
int len(const E&e){int n=0;for(auto&t:e)n+=t.o>=SQ?2:1;return n;}
struct Data{int N,K;vector<V> x;V y,w;}; // columns
// value at every row, and slopes by every number inside (numbers of one branch lie side by side, so one row per number is enough)
bool eval(const E&e,const Data&d,Ws&w,bool grad){ int N=d.N,sp=0,np=0;static thread_local int lo[ST+2]; const int n=N;
 for(auto&t:e){ if(sp>=ST-1)return false; if(t.o==C_){R*a=&w.s[sp][0];for(int i=0;i<n;i++)a[i]=t.v;lo[sp]=np;if(grad){if(np>=MP)return false;R*g=&w.D[np][0];for(int i=0;i<n;i++)g[i]=1;}np++;sp++;} else if(t.o==V_){memcpy(&w.s[sp][0],&d.x[(int)t.v][0],n*sizeof(R));lo[sp]=np;sp++;}
  else if(t.o<SQ){ R*__restrict a=&w.s[sp-2][0];R*__restrict b=&w.s[sp-1][0];int l=lo[sp-2],m=lo[sp-1]; if(t.o==ADD)for(int i=0;i<n;i++)a[i]+=b[i]; else if(t.o==MUL){if(grad){for(int p=l;p<m;p++){R*__restrict g=&w.D[p][0];for(int i=0;i<n;i++)g[i]*=b[i];}for(int p=m;p<np;p++){R*__restrict g=&w.D[p][0];for(int i=0;i<n;i++)g[i]*=a[i];}}for(int i=0;i<n;i++)a[i]*=b[i];}
   else{for(int i=0;i<n;i++)b[i]=1/b[i];for(int i=0;i<n;i++)a[i]*=b[i];if(grad){for(int p=l;p<m;p++){R*__restrict g=&w.D[p][0];for(int i=0;i<n;i++)g[i]*=b[i];}for(int p=m;p<np;p++){R*__restrict g=&w.D[p][0];for(int i=0;i<n;i++)g[i]*=-a[i]*b[i];}}} sp--; }
  else { R*__restrict a=&w.s[sp-1][0];R*__restrict q=&w.t[0];int l=lo[sp-1]; switch(t.o){
    case SQ:for(int i=0;i<n;i++){q[i]=2*a[i];a[i]*=a[i];}break; case CUBE:for(int i=0;i<n;i++){R z=a[i]*a[i];q[i]=3*z;a[i]*=z;}break; case SQRT:for(int i=0;i<n;i++){R z=sqrt(fabs(a[i]))+1e-12;q[i]=(a[i]<0?-.5:.5)/z;a[i]=z;}break; case EXP:for(int i=0;i<n;i++){R z=min(60.,a[i]);z=exp(z);q[i]=z;a[i]=z;}break; case LOG:for(int i=0;i<n;i++){R z=a[i]+(a[i]<0?-1e-12:1e-12);q[i]=1/z;a[i]=log(fabs(z));}break;
    case SIN:for(int i=0;i<n;i++)q[i]=cos(a[i]);for(int i=0;i<n;i++)a[i]=sin(a[i]);break; case COS:for(int i=0;i<n;i++)q[i]=-sin(a[i]);for(int i=0;i<n;i++)a[i]=cos(a[i]);break; case TANH:for(int i=0;i<n;i++)a[i]=tanh(a[i]);for(int i=0;i<n;i++)q[i]=1-a[i]*a[i];break; case ABS:for(int i=0;i<n;i++){q[i]=a[i]<0?-1:1;a[i]=fabs(a[i]);}break; case INV:for(int i=0;i<n;i++){R z=1/a[i];q[i]=-z*z;a[i]=z;}break;
    default:{int k=t.o-CON;if(k<0||k>=(int)CC.size())return false;const Concept&c=CC[k];int m=c.y.size();for(int i=0;i<n;i++){R u=(a[i]-c.lo)/c.h;if(!finite_bits(u)){a[i]=1e30;q[i]=0;continue;}if(!(u>0)){a[i]=c.y[0]+c.d[0]*u*c.h;q[i]=c.d[0];continue;}if(u>=m-1){a[i]=c.y[m-1]+c.d[m-1]*(u-(m-1))*c.h;q[i]=c.d[m-1];continue;}int j=u;R f=u-j,f2=f*f,f3=f2*f,A=c.y[j],B=c.y[j+1],p=c.d[j]*c.h,r=c.d[j+1]*c.h;a[i]=(2*f3-3*f2+1)*A+(f3-2*f2+f)*p+(3*f2-2*f3)*B+(f3-f2)*r;q[i]=((6*f2-6*f)*A+(3*f2-4*f+1)*p+(6*f-6*f2)*B+(3*f2-2*f)*r)/c.h;}} }
   if(grad)for(int p=l;p<np;p++){R*__restrict g=&w.D[p][0];for(int i=0;i<n;i++)g[i]*=q[i];} } } return sp==1; }
R sse(const V&p,const Data&d){R s=0;for(int i=0;i<d.N;i++){R e=(p[i]-d.y[i])*d.w[i];s+=e*e;}return s/d.N;}
inline bool okv(R v){return v<1e30&&v>=0;} // -ffast-math: no NaN tests, so a wild value is caught by size
bool solve(vector<R>&A,V&b,int n){ for(int i=0;i<n;i++){for(int j=0;j<=i;j++){R s=A[i*n+j];for(int k=0;k<j;k++)s-=A[i*n+k]*A[j*n+k];if(i==j){if(!(s>1e-300))return false;A[i*n+i]=sqrt(s);}else A[i*n+j]=s/A[j*n+j];}} for(int i=0;i<n;i++){R s=b[i];for(int k=0;k<i;k++)s-=A[i*n+k]*b[k];b[i]=s/A[i*n+i];}for(int i=n-1;i>=0;i--){R s=b[i];for(int k=i+1;k<n;k++)s-=A[k*n+i]*b[k];b[i]=s/A[i*n+i];}return true; }
R lm(E&e,const Data&d,Ws&w,int its,R stop=0){ if(w.N!=d.N||w.s.empty())w.size(d.N); int P=npar(e);if(P>MP)return 1e30; if(!eval(e,d,w,P>0))return 1e30; R f=sse(w.s[0],d);if(!finite_bits(f)||!okv(f))return 1e30;if(!P)return f; R la=1e-3;vector<int> at;for(size_t i=0;i<e.size();i++)if(e[i].o==C_)at.push_back(i); V JT(P*P),g(P),r(d.N); int bad=0;
 for(int it=0;it<its;it++){ for(int i=0;i<d.N;i++)r[i]=(w.s[0][i]-d.y[i])*d.w[i]*d.w[i]; for(int p=0;p<P;p++){const R*a=&w.D[p][0];R s=0;for(int i=0;i<d.N;i++)s+=a[i]*r[i];g[p]=s;for(int q=0;q<=p;q++){const R*b=&w.D[q][0];R t=0;for(int i=0;i<d.N;i++)t+=a[i]*b[i]*d.w[i]*d.w[i];JT[p*P+q]=JT[q*P+p]=t;}if(!finite_bits(s))return f;} bool up=false;R f1=f;
  for(int t=0;t<7;t++){ V A=JT,b(P);for(int p=0;p<P;p++){A[p*P+p]+=la*JT[p*P+p]+1e-14*d.N;b[p]=-g[p];}if(!solve(A,b,P)){la=la*10+1e-6;continue;} E q=e;bool ok=true;for(int p=0;p<P;p++){q[at[p]].v+=b[p];ok&=finite_bits(b[p]);}if(!ok){la*=10;continue;} if(eval(q,d,w,true)){f1=sse(w.s[0],d);if(finite_bits(f1)&&f1<f){e=q;up=true;la=max(la*.15,1e-12);break;}} la=la*6+1e-9; }
  if(!up){eval(e,d,w,true);break;} R gain=(f-f1)/f;f=f1;if(f<=stop)break;if(gain<1e-3){if(++bad>(its>60?12:2))break;}else bad=0;if(gain<1e-9)break; } return f; }
string str(const E&e){string s;char b[40];for(auto&t:e){if(t.o==C_)snprintf(b,40,"%.17g ",t.v);else if(t.o==V_)snprintf(b,40,"x%d ",(int)t.v);else if(t.o<SQ)snprintf(b,40,"%s ",t.o==ADD?"+":t.o==MUL?"*":"/");else if(t.o<CON)snprintf(b,40,"%s ",NM[t.o-SQ]);else snprintf(b,40,"F%d ",t.o-CON);s+=b;}return s;}
E parse(const char*c){E e;string s;for(;;c++){if(*c&&*c!=' '){s+=*c;continue;}if(s.size()){Tk t{-1,0};if(s=="+")t.o=ADD;else if(s=="*")t.o=MUL;else if(s=="/")t.o=DIV_;else if(s[0]=='x'&&isdigit(s[1])){t.o=V_;t.v=atoi(s.c_str()+1);}else if(s[0]=='F'&&s.size()>1&&isdigit(s[1]))t.o=CON+atoi(s.c_str()+1);else{for(int i=0;i<10;i++)if(s==NM[i])t.o=SQ+i;if(t.o<0){t.o=C_;t.v=atof(s.c_str());}}e.push_back(t);s="";}if(!*c)break;}return e;}
// numbers folded, ones and nothings removed
E tidy(const E&e){ vector<E> st;auto num=[](const E&a){return a.size()==1&&a[0].o==C_;}; for(auto&t:e){if(t.o<=V_){st.push_back({t});continue;}if(t.o<SQ){E b=st.back();st.pop_back();E a=st.back();st.pop_back();if(num(a)&&num(b)){R v=t.o==ADD?a[0].v+b[0].v:t.o==MUL?a[0].v*b[0].v:a[0].v/b[0].v;st.push_back({{C_,v}});continue;}
   if(t.o==ADD&&num(a)&&a[0].v==0){st.push_back(b);continue;}if(t.o==ADD&&num(b)&&b[0].v==0){st.push_back(a);continue;}if(t.o==MUL&&((num(a)&&a[0].v==0)||(num(b)&&b[0].v==0))){st.push_back({{C_,0.}});continue;}if(t.o!=ADD&&num(b)&&b[0].v==1){st.push_back(a);continue;}if(t.o==MUL&&num(a)&&a[0].v==1){st.push_back(b);continue;}
   if(t.o==DIV_&&num(b)&&b[0].v!=0){R v=1/b[0].v;b[0].v=v;E r=a;r.push_back(b[0]);r.push_back({MUL,0});st.push_back(r);continue;}
   // number * (number * z)   number + (number + z)
   if(t.o<=MUL){ if(num(b))swap(a,b); if(num(a)&&b.size()>2&&b.back().o==t.o){int m=b.size()-2,s=start(b,m);E y(b.begin()+s,b.end()-1),x(b.begin(),b.begin()+s);if(num(y))swap(x,y);if(num(x)){E r={{C_,t.o==ADD?a[0].v+x[0].v:a[0].v*x[0].v}};r.insert(r.end(),y.begin(),y.end());r.push_back({t.o,0});st.push_back(r);continue;}} }
   a.insert(a.end(),b.begin(),b.end());a.push_back(t);st.push_back(a);}else{E&a=st.back();if(num(a)){Data d;d.N=1;Ws w;w.size(1);E q=a;q.push_back(t);if(eval(q,d,w,false))a={{C_,w.s[0][0]}};continue;}a.push_back(t);}} return st[0]; }
struct It{E e;R f,v;int n;}; // fitted error, error on rows not fitted to, length
struct Search{ Data tr,va;Ws w,wv;mt19937 g;vector<int> U;vector<E> pool;map<int,vector<It>> best;long tried=0;int MAXL=40;R floor_=0; double T0=0;
 R u(){return uniform_real_distribution<R>(0,1)(g);} int ri(int n){return n>0?g()%n:0;} R nr(){return normal_distribution<R>(0,1)(g);} 
 void aff(E&e,bool shift=true){R a=(u()<.5?-1:1)*exp(nr()*1.2);e.push_back({C_,a});e.push_back({MUL,0});if(shift){e.push_back({C_,nr()*1.5});e.push_back({ADD,0});}}
 E atom(int d=0){ R r=u(); if(pool.size()&&r<.18&&!d)return pool[ri(pool.size())]; if(r<.45||d>1)return {{V_,(R)ri(tr.K)}}; if(r<.55){E a=atom(d+1),b=atom(d+1);a.insert(a.end(),b.begin(),b.end());a.push_back({u()<.75?MUL:DIV_,0});return a;} E a=atom(d+1);int o=U[ri(U.size())];if(o==SQ||o==CUBE||o==INV||o==ABS||o==SQRT||o==LOG){if(u()<.5)aff(a);}else aff(a,u()<.6);a.push_back({o,0});return a; }
 R val(const E&e){ if(!va.N)return 0; if(wv.N!=va.N)wv.size(va.N); if(!eval(e,va,wv,false))return 1e30;R f=sse(wv.s[0],va);return finite_bits(f)?f:1e30; }
 // the best start for the numbers inside a new part: many draws, the part's size settled by least squares
 bool grow(const E&p,E&out){ if(w.N!=tr.N)w.size(tr.N); if(!eval(p,tr,w,false))return false; V b=w.s[0]; int N=tr.N; int kind=u()<.6?0:1; E a0=atom(); int np=npar(a0),tri=np?12:1; R bg=-1;E ba;R bc=0,bd=0; for(int t=0;t<tri;t++){ E a=a0;if(t)for(auto&k:a)if(k.o==C_)k.v=(u()<.5?-1:1)*exp(nr()*1.2); if(!eval(a,tr,w,false))continue; const V&s=w.s[0]; R Sa=0,Sb=0,ab=0,ar=0,br=0; for(int i=0;i<N;i++){R q=tr.w[i]*tr.w[i],z=kind?s[i]*b[i]:s[i],o=kind?b[i]:1,r=tr.y[i]-(kind?0:b[i]);Sa+=q*z*z;Sb+=q*o*o;ab+=q*z*o;ar+=q*z*r;br+=q*o*r;} R D=Sa*Sb-ab*ab;if(!finite_bits(D)||!(D>1e-12*Sa*Sb))continue;R c=(ar*Sb-br*ab)/D,d=(br*Sa-ar*ab)/D,gn=c*ar+d*br;if(finite_bits(gn)&&gn>bg){bg=gn;ba=a;bc=c;bd=d;} } if(bg<0)return false; out=p; if(!kind){out.insert(out.end(),ba.begin(),ba.end());out.push_back({C_,bc});out.push_back({MUL,0});out.push_back({ADD,0});if(u()<.4){out.push_back({C_,bd});out.push_back({ADD,0});}} else {E q=ba;q.push_back({C_,bc});q.push_back({MUL,0});if(u()<.7){q.push_back({C_,bd});q.push_back({ADD,0});}out.insert(out.end(),q.begin(),q.end());out.push_back({MUL,0});} return true; }
 E change(const E&p){ E e=p; for(int t=0;t<8;t++){ R r=u();int i=ri(e.size()),s=start(e,i);E sub(e.begin()+s,e.begin()+i+1),nw; auto put=[&](const E&n){E o(e.begin(),e.begin()+s);o.insert(o.end(),n.begin(),n.end());o.insert(o.end(),e.begin()+i+1,e.end());return o;};
   if(r<.4){E o;if(grow(e,o))return o;continue;} if(r<.52){nw=sub;E a=atom();if(u()<.5)aff(a);nw.insert(nw.end(),a.begin(),a.end());nw.push_back({u()<.45?ADD:u()<.65?MUL:DIV_,0});return put(nw);} if(r<.62){nw=sub;aff(nw,u()<.6);nw.push_back({U[ri(U.size())],0});return put(nw);} if(r<.72)return put(atom());
   if(r<.80){if(sub.back().o<=V_)continue;if(sub.back().o>=SQ){nw.assign(sub.begin(),sub.end()-1);}else{int m=start(sub,sub.size()-2);nw=u()<.5?E(sub.begin(),sub.begin()+m):E(sub.begin()+m,sub.end()-1);}return put(nw);} if(r<.86){if(e[i].o>=SQ)e[i].o=U[ri(U.size())];else if(e[i].o==V_)e[i].v=ri(tr.K);else if(e[i].o>V_)e[i].o=2+ri(3);else continue;return e;}
   if(r<.95){auto it=best.begin();advance(it,ri(best.size()));if(it->second.empty())continue;const E&o=it->second[ri(it->second.size())].e;int j=ri(o.size()),q=start(o,j);return put(E(o.begin()+q,o.begin()+j+1));} for(auto&k:e)if(k.o==C_&&u()<.4)k.v=k.v*exp(nr()*.7)*(u()<.1?-1:1);return e; } return e; }
 bool keep(const E&e0,int its){ E e=tidy(e0);int n=len(e);if(n>MAXL||npar(e)>16)return false; tried++; auto&bk=best[n]; bk.reserve(8); R lim=bk.size()?bk[0].f:1e30; for(auto&z:best){if(z.first>n)break;if(z.second.size())lim=min(lim,z.second[0].f);} R f=lm(e,tr,w,6); if(!(f<1e29))return false; bool good=f<lim*4; if(good)f=lm(e,tr,w,its); size_t wd=4; if(bk.size()>=wd&&f>=bk.back().f)return false; for(auto&z:bk)if(fabs(z.f-f)<=1e-7*f+1e-300)return false; It it{e,f,val(e),n};bk.push_back(it);sort(bk.begin(),bk.end(),[](const It&a,const It&b){return a.f<b.f;});if(bk.size()>wd)bk.pop_back();return true; }
 void run(double sec){ double t0=cpu(); vector<E> st{{{C_,.5}}};for(int k=0;k<tr.K;k++){st.push_back({{V_,(R)k},{C_,1.},{MUL,0},{C_,0.},{ADD,0}});} for(auto&e:st)keep(e,20); int stale=0; while(cpu()-t0<sec){ // a parent: any length, the shorter and the newer alike; the front oftener
    vector<int> ks;for(auto&z:best)if(z.second.size())ks.push_back(z.first); int k=ks[u()<.5?ri(ks.size()):max(ri(ks.size()),ri(ks.size()))]; auto&b=best[k]; const It&p=b[u()<.55?0:ri(b.size())]; E e=change(p.e); if(e.size()>60)continue; keep(e,40); if(++stale%200==0&&floor_>0){R m=1e30;for(auto&z:best)if(z.second.size())m=min(m,z.second[0].f);if(m<=floor_)break;} } }
};
extern "C" {
double cpu_(){return cpu();} void concept_clear(){CC.clear();} int concept_add(double lo,double h,int n,const double*y,const double*d){Concept c;c.lo=lo;c.h=h;c.y.assign(y,y+n);c.d.assign(d,d+n);CC.push_back(c);return CC.size()-1;}
static Data mk(int N,int K,const double*x,const double*y,const double*w){Data d;d.N=N;d.K=K;d.x.assign(K,V(N));for(int i=0;i<N;i++)for(int k=0;k<K;k++)d.x[k][i]=x[i*K+k];d.y.assign(y,y+N);if(w)d.w.assign(w,w+N);else d.w.assign(N,1);return d;}
// ops: numbers of the unary operations allowed; seeds: expressions to begin from, parts to draw on (one per line). out: "length \t fitted \t unseen \t expression" per line. -> expressions tried
long search(int N,int K,const double*x,const double*y,const double*w,int Nv,const double*xv,const double*yv,const double*wv,const int*ops,int nops,const char*seeds,const char*parts,double sec,double fl,int maxl,int seed,char*out,int cap){
 Search S;S.g.seed(seed);S.tr=mk(N,K,x,y,w);S.va=mk(Nv,K,xv,yv,wv);S.U.assign(ops,ops+nops);S.floor_=fl;S.MAXL=maxl; auto lines=[](const char*s){vector<string> o;string t;for(;;s++){if(*s&&*s!='\n'){t+=*s;continue;}if(t.size())o.push_back(t);t="";if(!*s)break;}return o;}; for(auto&l:lines(parts))S.pool.push_back(parse(l.c_str()));for(auto&l:lines(seeds))S.keep(parse(l.c_str()),60); S.run(sec);
 string o;R m=1e300;char b[90];for(auto&z:S.best)for(size_t i=0;i<z.second.size();i++){It&t=z.second[i];if(i&&t.f>1.5*z.second[0].f)break;if(!i&&t.f>=m*.999)break;if(!i)m=t.f;snprintf(b,90,"%d\t%.6g\t%.6g\t",t.n,t.f,t.v);o+=b+str(t.e)+"\n";} snprintf(out,cap,"%s",o.c_str());return S.tried; }
// fit the numbers of one expression; the fitted expression is written back
double fit(int N,int K,const double*x,const double*y,const double*w,const char*e,int its,char*out,int cap){Data d=mk(N,K,x,y,w);Ws q;E a=parse(e);R f=lm(a,d,q,its);snprintf(out,cap,"%s",str(a).c_str());return f;}
int value(int N,int K,const double*x,const char*e,double*o){vector<double> y(N,0);Data d=mk(N,K,x,&y[0],0);Ws q;q.size(N);E a=parse(e);if(!eval(a,d,q,false))return 0;memcpy(o,&q.s[0][0],N*sizeof(R));return 1;}
}
