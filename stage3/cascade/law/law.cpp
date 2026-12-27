// A first look outside: laws of physics and engineering, each seen only as numbers. The vocabulary has products and powers of the variables and nothing else: no exp, no cos.
// The same round as in cas.cpp: write every open law with what is known, look for one unknown function that several laws share, make it exact, add it, write the rest again.
// Exact here = the smallest machine that carries one or two numbers along and changes them by a fixed linear rule (g'=a g+c ; g''=a g'+b g+c). Its numbers are found, not given.
// ./law <seed> <grow 0|1> <noise>      g++ -O3 -march=native -ffast-math -std=c++17 law.cpp -o law
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <string>
#include <random>
#include <algorithm>
#include <functional>
#include <ctime>
using namespace std; typedef double R; typedef vector<R> V; const int N=16;
double cpu(){timespec t;clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t);return t.tv_sec+t.tv_nsec*1e-9;}
mt19937 rg; R U(R a,R b){return uniform_real_distribution<R>(a,b)(rg);} R G(){return normal_distribution<R>(0,1)(rg);}
struct Law{const char*n;vector<string> v;vector<pair<R,R>> range;function<R(const V&)> f;int stage;};
pair<R,R> W={.5,2},TT={.3,2.5};
vector<Law> LEARN={ // written from the textbooks; units chosen so that constants are one
{"radioactive decay",{"N0","lam","t"},{W,W,TT},[](const V&x){return x[0]*exp(-x[1]*x[2]);},1},
{"capacitor discharge",{"V0","t","R","C"},{W,TT,W,W},[](const V&x){return x[0]*exp(-x[1]/(x[2]*x[3]));},1},
{"Beer-Lambert",{"I0","eps","c","l"},{W,W,W,W},[](const V&x){return x[0]*exp(-x[1]*x[2]*x[3]);},1},
{"barometric",{"P0","m","h","T"},{W,W,W,W},[](const V&x){return x[0]*exp(-x[1]*x[2]/x[3]);},1},
{"Arrhenius",{"A","Ea","T"},{W,W,W},[](const V&x){return x[0]*exp(-x[1]/x[2]);},1},
{"RL current decay",{"I0","R","t","L"},{W,W,TT,W},[](const V&x){return x[0]*exp(-x[1]*x[2]/x[3]);},1},
{"drug clearance",{"D","Vd","CL","t"},{W,W,W,TT},[](const V&x){return x[0]/x[1]*exp(-x[2]*x[3]/x[1]);},1},
{"capstan",{"T0","mu","th"},{W,{.1,1},{.3,3}},[](const V&x){return x[0]*exp(x[1]*x[2]);},1},
{"damped oscillation",{"A","gam","om","t"},{W,{.2,1},W,TT},[](const V&x){return x[0]*exp(-x[1]*x[3])*cos(x[2]*x[3]);},2},
{"damped spring",{"A","b","m","om","t"},{W,{.3,1.5},W,W,TT},[](const V&x){return x[0]*exp(-x[1]*x[4]/(2*x[2]))*cos(x[3]*x[4]);},2},
{"RLC ringing",{"V0","R","L","om","t"},{W,{.3,1.5},W,W,TT},[](const V&x){return x[0]*exp(-x[1]*x[4]/(2*x[2]))*cos(x[3]*x[4]);},2},
{"wave in a lossy medium",{"E0","al","k","z"},{W,{.2,1},W,TT},[](const V&x){return x[0]*exp(-x[1]*x[3])*cos(x[2]*x[3]);},2},
{"free induction decay",{"M0","T2","om","t"},{W,{1,4},W,TT},[](const V&x){return x[0]*exp(-x[3]/x[1])*cos(x[2]*x[3]);},2},
{"muon spin precession",{"A","lam","B","t"},{W,{.2,1},W,TT},[](const V&x){return x[0]*exp(-x[1]*x[3])*cos(x[2]*x[3]);},2},
{"room mode, damping ratio",{"p0","zet","om","t"},{W,{.1,.6},W,TT},[](const V&x){return x[0]*exp(-x[1]*x[2]*x[3])*cos(x[2]*x[3]);},2},
};
vector<Law> NEW={ // never used in learning
{"capacitor charging",{"V0","t","R","C"},{W,TT,W,W},[](const V&x){return x[0]*(1-exp(-x[1]/(x[2]*x[3])));},1},
{"falling with drag",{"m","g","b","t"},{W,W,W,TT},[](const V&x){return x[0]*x[1]/x[2]*(1-exp(-x[2]*x[3]/x[0]));},1},
{"Planck occupation",{"w","T"},{W,W},[](const V&x){return 1/(exp(x[0]/x[1])-1);},1},
{"Fermi occupation",{"E","T"},{W,W},[](const V&x){return 1/(exp(x[0]/x[1])+1);},1},
{"diode",{"Is","V","Vt"},{W,W,W},[](const V&x){return x[0]*(exp(x[1]/x[2])-1);},1},
{"tunnelling estimate",{"k","L","A"},{W,W,W},[](const V&x){return x[2]*exp(-2*x[0]*x[1]);},1},
{"simple harmonic motion",{"A","om","t"},{W,W,TT},[](const V&x){return x[0]*cos(x[1]*x[2]);},2},
{"standing wave",{"A","k","x","om","t"},{W,W,TT,W,TT},[](const V&x){return 2*x[0]*cos(x[1]*x[2])*cos(x[3]*x[4]);},2},
{"Malus",{"I0","th"},{W,{.1,1.5}},[](const V&x){return x[0]*cos(x[1])*cos(x[1]);},2},
{"law of cosines term",{"a","b","th"},{W,W,{.1,3}},[](const V&x){return 2*x[0]*x[1]*cos(x[2]);},2},
{"Newton gravity",{"m1","m2","r"},{W,W,W},[](const V&x){return x[0]*x[1]/(x[2]*x[2]);},0},
{"kinetic energy",{"m","v"},{W,W},[](const V&x){return x[0]*x[1]*x[1]/2;},0},
};
// ---- the machine: carries g and g', changed by a fixed rule; run by small steps with sums and products only
struct Mch{int ord=1;R a=0,b=0,c=0,g0=1,h0=0; vector<R> tb; static constexpr R H=.02; // table on 0..30
 void run(R top){int n=top/H+3;tb.resize(n);R g=g0,h=h0;for(int i=0;i<n;i++){tb[i]=g;auto d=[&](R g,R h,R&dg,R&dh){if(ord==1){dg=a*g+c;dh=0;}else{dg=h;dh=a*h+b*g+c;}};R k1,l1,k2,l2,k3,l3,k4,l4;d(g,h,k1,l1);d(g+H/2*k1,h+H/2*l1,k2,l2);d(g+H/2*k2,h+H/2*l2,k3,l3);d(g+H*k3,h+H*l3,k4,l4);g+=H/6*(k1+2*k2+2*k3+k4);h+=H/6*(l1+2*l2+2*l3+l4);if(!(fabs(g)<1e12))g=1e12,h=0;}}
 R at(R u)const{R x=u/H;int i=x;if(i<0||i+2>=(int)tb.size())return NAN;R f=x-i;if(i<1)return tb[i]+f*(tb[i+1]-tb[i])+f*(f-1)/2*(tb[i+2]-2*tb[i+1]+tb[i]);return tb[i]+f*(tb[i+1]-tb[i-1])/2+f*f/2*(tb[i+1]-2*tb[i]+tb[i-1]);} };
struct P{const Law*l;vector<V> x;V y;bool done=false;string how;}; // a law as the learner sees it: N rows of numbers
P make(const Law&l,R noise,int n=N){P p;p.l=&l;for(int i=0;i<n;i++){V x;for(auto&r:l.range)x.push_back(U(r.first,r.second));p.x.push_back(x);p.y.push_back(l.f(x)*(1+noise*G()));}return p;}
struct Mono{vector<int> e;R c;int nz;}; R mono(const Mono&m,const V&x){R r=m.c;for(size_t i=0;i<x.size();i++){if(m.e[i]==1)r*=x[i];else if(m.e[i]==-1)r/=x[i];}return r;}
vector<Mono> monos(int k,int most,bool cs){vector<Mono> o;int t=pow(3,k)+.5;for(int z=0;z<t;z++){Mono m;m.nz=0;int q=z;for(int i=0;i<k;i++){m.e.push_back(q%3-1);m.nz+=q%3!=1;q/=3;}if(m.nz>most)continue;for(R c:{1.,.5,2.}){m.c=c;o.push_back(m);if(!cs)break;}}stable_sort(o.begin(),o.end(),[](const Mono&a,const Mono&b){return a.nz+(a.c!=1)<b.nz+(b.c!=1);});return o;}
string say(const Mono&m,const Law&l){string s;char b[20];if(m.c!=1){snprintf(b,20,"%g",m.c);s=b;}for(size_t i=0;i<m.e.size();i++)if(m.e[i]){s+=(s.empty()?"":" ")+l.v[i]+(m.e[i]<0?"^-1":"");}return s.empty()?"1":s;}
vector<Mch> F; bool GROW=true;
struct Cd{int o,s,sj,si,i;float q;R u[N],z[N];}; // y = outer * known(slot)^±1 * unknown(inner)
struct Sheet{vector<Mono> O,I;vector<Cd> top;};
// all ways to write a law around one unknown function; those kept in which the rest, put in order of the inside, runs smoothly
void sheet(const P&p,Sheet&S,size_t keep){ int k=p.l->v.size();S.O=monos(k,2,false);S.I=monos(k,4,true);S.I.erase(S.I.begin(),S.I.begin()+3); /* the empty inside */ S.top.clear(); int nI=S.I.size(); vector<array<float,N>> io(S.O.size()); for(size_t a=0;a<S.O.size();a++)for(int j=0;j<N;j++)io[a][j]=1/mono(S.O[a],p.x[j]); vector<array<R,N>> iu(nI);vector<array<int,N>> pr(nI);vector<char> ok(nI,1); for(int a=0;a<nI;a++){for(int j=0;j<N;j++){iu[a][j]=mono(S.I[a],p.x[j]);pr[a][j]=j;if(iu[a][j]>25)ok[a]=0;}sort(pr[a].begin(),pr[a].end(),[&](int x,int y){return iu[a][x]<iu[a][y];});}
 vector<pair<float,array<int,5>>> best;float cut=1e9; auto go=[&](int s,int sj,int si,const array<float,N>&k_){ for(size_t o=0;o<S.O.size();o++){float z[N],mn=1e30,mx=-1e30,m=0;for(int j=0;j<N;j++){z[j]=(float)p.y[j]*io[o][j]*k_[j];m+=z[j];}m/=N;float v=0;for(int j=0;j<N;j++)v+=(z[j]-m)*(z[j]-m);float mm=0;for(int j=0;j<N;j++)mm+=z[j]*z[j];if(!(v>1e-3f*mm)||!(mm<1e20f))continue; // constant: nothing left to explain
   for(int i=0;i<nI;i++){if(!ok[i])continue;const int*q=&pr[i][0];float d=0;for(int j=1;j<N;j++){float e=z[q[j]]-z[q[j-1]];d+=e*e;}float r=d/v;if(r<cut){best.push_back({r,{(int)o,s,sj,si,i}});if(best.size()>4*keep){nth_element(best.begin(),best.begin()+keep,best.end());best.resize(keep);cut=0;for(auto&b:best)cut=max(cut,b.first);}}}} };
 array<float,N> one;one.fill(1);go(0,0,0,one); if(GROW)for(size_t j=0;j<F.size();j++)for(int i=0;i<nI;i++){if(!ok[i])continue;array<float,N> a,b;bool g=true;for(int r=0;r<N;r++){R v=F[j].at(iu[i][r]);if(!(fabs(v)>1e-4)){g=false;break;}a[r]=1/v;b[r]=v;}if(g){go(1,j,i,a);go(-1,j,i,b);}}
 sort(best.begin(),best.end());if(best.size()>keep)best.resize(keep);for(auto&b:best){Cd c;c.q=b.first;c.o=b.second[0];c.s=b.second[1];c.sj=b.second[2];c.si=b.second[3];c.i=b.second[4];for(int j=0;j<N;j++){c.u[j]=iu[c.i][j];R z=p.y[j]*io[c.o][j];if(c.s)z*=pow(F[c.sj].at(iu[c.si][j]),-c.s);c.z[j]=z;}S.top.push_back(c);} }
R NOISE=.005; R miss(const Mch&m,const Cd&c,bool inv=false){R s=0,sc=0;for(int j=0;j<N;j++)sc+=c.z[j]*c.z[j]/N;sc=sqrt(sc);for(int j=0;j<N;j++){R g=m.at(c.u[j]),z=c.z[j];if(inv)g=1/g;R e=(g-z)/(NOISE*fabs(z)+.1*NOISE*sc);if(!(fabs(e)<1e6))return 1e9;s+=e*e;}return s/N;} // 1 = as good as the noise allows
static const int SH[6][5]={{1,1,0,0,0},{1,1,0,1,0},{2,0,1,0,1},{2,1,1,0,1},{2,0,1,1,1},{2,1,1,1,1}}; // order, and which numbers of the rule may differ from nothing
bool fit(const vector<const Cd*>&cs,int sh,const Mch*from,Mch&out,R&err){ err=1e9;R top=0;for(auto c:cs)for(int j=0;j<N;j++)top=max(top,c->u[j]); vector<Mch> st; if(from)st.push_back(*from);else for(R w:SH[sh][0]==1?vector<R>{-.3,-1.5,.5}:vector<R>{-.3,-1,-4,.5}){Mch m;m.ord=SH[sh][0];(m.ord==1?m.a:m.b)=w;R mn=1e9;for(int j=0;j<N;j++)if(cs[0]->u[j]<mn)mn=cs[0]->u[j],m.g0=cs[0]->z[j];st.push_back(m);}
 for(auto m:st){ vector<R*> pp;auto ptr=[&](Mch&m){vector<R*> p{&m.g0};if(SH[sh][1])p.push_back(&m.a);if(SH[sh][2])p.push_back(&m.b);if(SH[sh][3])p.push_back(&m.c);if(SH[sh][4])p.push_back(&m.h0);return p;}; auto res=[&](Mch&m,V&r){m.run(top);r.clear();for(auto c:cs){R sc=0;for(int j=0;j<N;j++)sc+=c->z[j]*c->z[j]/N;sc=sqrt(sc);for(int j=0;j<N;j++){R e=(m.at(c->u[j])-c->z[j])/(NOISE*fabs(c->z[j])+.1*NOISE*sc);r.push_back(isfinite(e)?max(-1e6,min(1e6,e)):1e6);}}R s=0;for(R v:r)s+=v*v;return s/r.size();};
  V r;R e=res(m,r),la=1e-2;for(int it=0;it<40;it++){auto p=ptr(m);int n=p.size();vector<V> J(n);for(int i=0;i<n;i++){Mch q=m;R h=1e-5*(1+fabs(*p[i]));*ptr(q)[i]+=h;V r2;res(q,r2);J[i]=r2;for(size_t k=0;k<r.size();k++)J[i][k]=(r2[k]-r[k])/h;} vector<V> A(n,V(n+1));for(int i=0;i<n;i++){for(int j=0;j<n;j++)for(size_t k=0;k<r.size();k++)A[i][j]+=J[i][k]*J[j][k];for(size_t k=0;k<r.size();k++)A[i][n]-=J[i][k]*r[k];} bool up=false;for(int t=0;t<6&&!up;t++){auto B=A;for(int i=0;i<n;i++)B[i][i]*=1+la,B[i][i]+=1e-12;for(int i=0;i<n;i++){int b=i;for(int j=i;j<n;j++)if(fabs(B[j][i])>fabs(B[b][i]))b=j;swap(B[i],B[b]);for(int j=0;j<n;j++)if(j!=i){R f=B[j][i]/B[i][i];for(int k=i;k<=n;k++)B[j][k]-=f*B[i][k];}}Mch q=m;auto pq=ptr(q);for(int i=0;i<n;i++)*pq[i]+=B[i][n]/B[i][i];V r2;R e2=res(q,r2);if(e2<e){up=e2<e*(1-1e-4);m=q;r=r2;e=e2;la*=.2;if(!up)break;}else la*=5;}if(!up)break;}
  if(e<err){err=e;out=m;} } return err<1e8; }
int main(int c,char**v){ int seed=atoi(v[1]);GROW=atoi(v[2]);NOISE=atof(v[3]);R FL=NOISE;NOISE=max(NOISE,.002);rg.seed(seed*7919+1); double t0=cpu(); vector<P> H;for(auto&l:LEARN)H.push_back(make(l,FL));shuffle(H.begin(),H.end(),rg); const R OKM=4; // within twice the noise
 for(int round=1;round<=6;round++){ vector<int> op;for(size_t i=0;i<H.size();i++)if(!H[i].done)op.push_back(i);if(op.empty())break; vector<Sheet> S(H.size());for(int i:op)sheet(H[i],S[i],400);
  R bs=0;Mch bm;int bsh=0;vector<pair<int,int>> bx; for(int i:op){ for(size_t q=0;q<min<size_t>(40,S[i].top.size());q++)for(int sh=0;sh<6;sh++){ Mch m;R e;if(!fit({&S[i].top[q]},sh,0,m,e)||e>OKM)continue; m.run(26);vector<pair<int,int>> ex;R s=-8-6*(SH[sh][1]+SH[sh][2]+SH[sh][3]+SH[sh][4]); for(int k:op){int w=-1;R we=OKM*1.5;for(size_t z=0;z<S[k].top.size();z++){R x=miss(m,S[k].top[z]);if(x<we){we=x;w=z;break;}}if(w>=0){ex.push_back({k,w});s+=N*log(.3/NOISE)*.5-log((R)S[k].O.size()*S[k].I.size()*(1+2*(GROW?F.size():0)*S[k].I.size()));}} if(ex.size()>=3&&s>bs){bs=s;bm=m;bx=ex;bsh=sh;} break; } }
  if(bs<=0){printf("round %d: %zu open, no function is shared by three laws (%.0f s)\n",round,op.size(),cpu()-t0);break;}
  vector<const Cd*> all;for(auto&z:bx)all.push_back(&S[z.first].top[z.second]);Mch m;R e;fit(all,bsh,&bm,m,e);// made exact: a number that may as well be a simple one is taken to be it
  {for(R*p:{&m.a,&m.b,&m.c,&m.g0,&m.h0}){R o=*p;*p=floor(o*2+.5)/2;m.run(26);R x=0;for(auto k:all)x+=miss(m,*k)/all.size();if(x>e*1.5+.2)*p=o;}m.run(60);R x=0;for(auto k:all)x+=miss(m,*k)/all.size();e=x;} F.push_back(m);
  if(m.ord==1)printf("round %d: %zu open -> G%zu: g' = %.4f g %+.4f, g(0) = %.4f   from %zu laws, misfit %.2f of the noise (%.0f s)\n",round,op.size(),F.size(),m.a,m.c,m.g0,bx.size(),sqrt(e),cpu()-t0);else printf("round %d: %zu open -> G%zu: g'' = %+.4f g' %+.4f g %+.4f, g(0) = %.4f, g'(0) = %.4f   from %zu laws, misfit %.2f of the noise (%.0f s)\n",round,op.size(),F.size(),m.a,m.b,m.c,m.g0,m.h0,bx.size(),sqrt(e),cpu()-t0);
  for(auto&z:bx){P&p=H[z.first];Cd&k=S[z.first].top[z.second];p.done=true;string s=say(S[z.first].O[k.o],*p.l);if(k.s)s+=" * G"+to_string(k.sj+1)+(k.s<0?"^-1":"")+"("+say(S[z.first].I[k.si],*p.l)+")";s+=" * G"+to_string(F.size())+"("+say(S[z.first].I[k.i],*p.l)+")";printf("    %-26s = %s\n",p.l->n,s.c_str());} if(GROW)for(auto&p:H)if(!p.done){ int k=p.l->v.size();auto O=monos(k,2,false),I=monos(k,4,true);I.erase(I.begin(),I.begin()+3);vector<pair<string,V>> kn;for(size_t g=0;g<F.size();g++)for(auto&i:I){V a(N),b(N);bool ok=true;for(int j=0;j<N;j++){a[j]=F[g].at(mono(i,p.x[j]));ok&=isfinite(a[j])&&fabs(a[j])>1e-6;b[j]=1/a[j];}if(!ok)continue;string t="G"+to_string(g+1)+"("+say(i,*p.l)+")";kn.push_back({t,a});kn.push_back({t+"^-1",b});} vector<V> ov;for(auto&o:O){V a(N);for(int j=0;j<N;j++)a[j]=p.y[j]/mono(o,p.x[j]);ov.push_back(a);}
   auto same=[&](const V&a,const V&b,const V*c){R s=0;for(int j=0;j<N;j++){R z=c?b[j]*(*c)[j]:b[j],e=(z/a[j]-1);if(fabs(e)>12*NOISE+.02)return false;e/=NOISE;s+=min(100.,e*e);}return s/N<4;}; for(size_t o=0;o<O.size()&&!p.done;o++){for(auto&a:kn)if(same(ov[o],a.second,0)){p.done=true;p.how=say(O[o],*p.l)+" * "+a.first;break;}} // two known ones: ask first whether the rest after one is another
   for(size_t o=0;o<O.size()&&!p.done;o++)for(size_t a=0;a<kn.size()&&!p.done;a++)for(size_t b=0;b<a;b++)if(same(ov[o],kn[a].second,&kn[b].second)){p.done=true;p.how=say(O[o],*p.l)+" * "+kn[a].first+" * "+kn[b].first;break;} if(p.done)printf("    %-26s = %s   (known ones suffice)\n",p.l->n,p.how.c_str()); }
  fflush(stdout); }
 int d1=0,d2=0,n1=0,n2=0;for(auto&p:H){(p.l->stage==1?n1:n2)++;if(p.done)(p.l->stage==1?d1:d2)++;} printf("explained: %d of %d with one unknown, %d of %d with two\n",d1,n1,d2,n2);
 // new laws: outer * (known^s1 [* known | + 1 | - 1 | 1 - ])^s2, chosen on 16 rows, judged on 200 rows with every range three times as wide where the machine reaches
 GROW=true; int right=0; for(size_t use=0;use<=F.size();use++){ right=0;string list;for(auto&l:NEW){mt19937 keep=rg;rg.seed(seed*31+(&l-&NEW[0]));P p=make(l,FL);Law w=l;for(auto&r:w.range)r.second=r.first+(r.second-r.first)*2;P t=make(w,0,200);rg=keep; int k=l.v.size();auto O=monos(k,3,true),I=monos(k,3,true);I.erase(I.begin(),I.begin()+3);R be=OKM*1.5;function<R(const V&)> bf;string how; auto test=[&](function<R(const V&)> f,function<string()> nm){R s=0,sc=0;for(R y:p.y)sc+=y*y/N;sc=sqrt(sc);for(int j=0;j<N;j++){R e=(f(p.x[j])-p.y[j])/(NOISE*fabs(p.y[j])+.02*NOISE*sc);s+=e*e;if(!(s<be*N))return;}be=s/N*.8;bf=f;how=nm();};
   if(k<=5){ for(auto&o:O)test([=](const V&x){return mono(o,x);},[&]{return say(o,l);}); // squares of one variable
     for(auto&o:O)for(int z=0;z<k;z++)if(o.e[z])test([=](const V&x){return mono(o,x)*(o.e[z]>0?x[z]:1/x[z]);},[&]{return say(o,l)+" "+l.v[z]+(o.e[z]>0?"":"^-1");}); }
   // the outer part follows from each row: y / inside must be a product of powers. checked through a table of all outer parts
   vector<V> ov(O.size(),V(N));for(size_t a=0;a<O.size();a++)for(int j=0;j<N;j++)ov[a][j]=mono(O[a],p.x[j]); auto outer=[&](const V&in,function<R(const V&)> f,function<string()> nm){for(int j=0;j<N;j++)if(!isfinite(in[j])||in[j]==0)return;for(size_t a=0;a<O.size();a++){R r0=p.y[0]/(ov[a][0]*in[0]);if(fabs(r0-1)>.1)continue;R r1=p.y[1]/(ov[a][1]*in[1]);if(fabs(r1-1)>.2)continue;Mono o=O[a];test([=](const V&x){return mono(o,x)*f(x);},[&]{return say(o,l)+" * "+nm();});}};
   for(size_t g=0;g<use;g++)for(auto&i:I){const Mch*m=&F[g];V a(N);for(int j=0;j<N;j++)a[j]=m->at(mono(i,p.x[j])); static const char*sg[]={"","1-","","",""}; for(int s=1;s>=-1;s-=2)for(int h=0;h<4;h++)for(int s2=1;s2>=-1;s2-=2){if(h==0&&s2<0)continue;auto w=[=](R q){if(s<0)q=1/q;q=h==0?q:h==1?1-q:h==2?q-1:q+1;return s2<0?1/q:q;};V in(N);for(int j=0;j<N;j++)in[j]=w(a[j]);outer(in,[=](const V&x){return w(m->at(mono(i,x)));},[&]{string b="G"+to_string(g+1)+"("+say(i,l)+")"+(s<0?"^-1":"");return "("+(h==1?"1-"+b:h==2?b+"-1":h==3?b+"+1":b)+")"+(s2<0?"^-1":"");});}
     if(i.nz<=2)for(size_t g2=0;g2<=g;g2++)for(auto&i2:I){if(i2.nz>2)continue;const Mch*m2=&F[g2];V in(N);for(int j=0;j<N;j++)in[j]=a[j]*m2->at(mono(i2,p.x[j]));outer(in,[=](const V&x){return m->at(mono(i,x))*m2->at(mono(i2,x));},[&]{return "G"+to_string(g+1)+"("+say(i,l)+") * G"+to_string(g2+1)+"("+say(i2,l)+")";});} }
   bool ok=(bool)bf;if(ok){int good=0;for(int j=0;j<200;j++)good+=fabs(bf(t.x[j])-t.y[j])<=.02*fabs(t.y[j])+.005;ok=good>=195;}right+=ok; if(use==F.size())list+=string("    ")+(ok?"right  ":bf?"WRONG  ":"none   ")+l.n+(how.size()?" = "+how:"")+"\n"; }
  printf("new laws right with the first %zu functions: %d of %zu\n%s",use,right,NEW.size(),list.c_str()); }
 printf("cpu %.0f s\n",cpu()-t0); }
