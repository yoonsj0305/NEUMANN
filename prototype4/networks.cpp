// conservation at the nodes, a law on every link: potentials and flows of the whole. g++ -O3 -march=native -std=c++17 -shared -fPIC networks.cpp -o networks.so
#include <cmath>
#include <vector>
#include <algorithm>
#include <cstring>
using namespace std; typedef double R; const int M=71;
// flow through a link with drop h (positive) and its slope dq/dh, from the table log h at log q
static inline void inv(const R*T,R lh,const R*g,R&q,R&s){ int i=int(upper_bound(T,T+M,lh)-T)-1; i=i<0?0:i>M-2?M-2:i; R n=(T[i+1]-T[i])/g[1]; R lq=g[0]+g[1]*i+(lh-T[i])/n; q=exp(lq); s=1/n; }
// nodes are numbered so that neighbours are near each other; everything farther than bw from the diagonal is zero
static thread_local int bw=0;
static bool chol(vector<R>&A,int n){ for(int j=0;j<n;j++){R*Aj=&A[size_t(j)*n];int k0=max(0,j-bw);R d=Aj[j];for(int k=k0;k<j;k++)d-=Aj[k]*Aj[k];if(!(d>0))return false;d=sqrt(d);Aj[j]=d;for(int i=j+1;i<n&&i<=j+bw;i++){R*Ai=&A[size_t(i)*n];R s=Ai[j];for(int k=max(0,i-bw);k<j;k++)s-=Ai[k]*Aj[k];Ai[j]=s/d;}}return true;}
static void back(const vector<R>&A,int n,vector<R>&b){ for(int i=0;i<n;i++){R s=b[i];for(int k=max(0,i-bw);k<i;k++)s-=A[size_t(i)*n+k]*b[k];b[i]=s/A[size_t(i)*n+i];}for(int i=n-1;i>=0;i--){R s=b[i];for(int k=i+1;k<n&&k<=i+bw;k++)s-=A[size_t(k)*n+i]*b[k];b[i]=s/A[size_t(i)*n+i];} }
extern "C" int solve(int n,int m,const int*a,const int*b,const R*T,R*H,const R*draw,const int*isf,R*q,const R*lift,const int*on,const R*g,R*adj,int worst,const int*order,const R*unused){
 vector<int> id(n,-1); int N=0; R hm=0; int nf=0; for(int i=0;i<n;i++)if(isf[i]){hm+=H[i];nf++;} if(!nf)return 0; hm/=nf;
 // nodes that no fixed node reaches cannot be fed
 vector<char> hit(n,0); vector<vector<int>> adjn(n); for(int l=0;l<m;l++)if(on[l]){adjn[a[l]].push_back(b[l]);adjn[b[l]].push_back(a[l]);} vector<int> st; for(int i=0;i<n;i++)if(isf[i]){hit[i]=1;st.push_back(i);} while(st.size()){int u=st.back();st.pop_back();for(int v:adjn[u])if(!hit[v]){hit[v]=1;st.push_back(v);}} int cut=0;
 for(int i=0;i<n;i++)if(!isf[i]&&!hit[i]){H[i]=-1e6; if(fabs(draw[i])>1e-12)cut++;}
 { vector<int> ord; vector<char> in(n,0); for(;;){ int s0=-1; size_t dg=1e9; for(int i=0;i<n;i++)if(!isf[i]&&hit[i]&&!in[i]&&adjn[i].size()<dg){dg=adjn[i].size();s0=i;} if(s0<0)break; for(int pass=0;pass<2;pass++){ vector<int> q{s0}; vector<char> v=in; v[s0]=1; for(size_t h=0;h<q.size();h++){int u=q[h]; vector<int> c; for(int w:adjn[u])if(!isf[w]&&!v[w]){v[w]=1;c.push_back(w);} sort(c.begin(),c.end(),[&](int x,int y){return adjn[x].size()<adjn[y].size();}); q.insert(q.end(),c.begin(),c.end());} if(pass){for(int u:q){in[u]=1;ord.push_back(u);}}else s0=q.back(); } } for(int k=int(ord.size())-1;k>=0;k--)id[ord[k]]=N++; }
 bw=0; for(int l=0;l<m;l++)if(on[l]&&hit[a[l]]&&id[a[l]]>=0&&id[b[l]]>=0)bw=max(bw,abs(id[a[l]]-id[b[l]]));
 // start from a guess with every link carrying a middling flow
 vector<R> c(m,0.),A(size_t(N)*N),r(N),f(m,0.); R tot=0; for(int i=0;i<n;i++)tot+=fabs(draw[i]); R q0=max(tot/(m+1.),1e-5)*2; for(int l=0;l<m;l++)if(on[l]){R x=(log(q0)-g[0])/g[1];int i=min(max(int(x),0),M-2);R lh=T[l*M+i]+(x-i)*(T[l*M+i+1]-T[l*M+i]);c[l]=q0/exp(lh);}
 auto assemble=[&](bool first){ fill(A.begin(),A.end(),0.); for(int i=0;i<n;i++)if(id[i]>=0)r[id[i]]=-draw[i]; for(int l=0;l<m;l++)if(on[l]&&hit[a[l]]){int i=id[a[l]],j=id[b[l]]; R Ha=H[a[l]],Hb=H[b[l]]; R e; // flow = f + c*(dh - h0): linear piece, e = part not depending on unknowns
   e=first?c[l]*lift[l]:f[l]-c[l]*(Ha-Hb); if(i>=0){A[size_t(i)*N+i]+=c[l];r[i]-=e;}else{} if(j>=0){A[size_t(j)*N+j]+=c[l];r[j]+=e;} if(i>=0&&j>=0){A[size_t(i)*N+j]-=c[l];A[size_t(j)*N+i]-=c[l];} if(i<0&&j>=0)r[j]+=c[l]*Ha; if(j<0&&i>=0)r[i]+=c[l]*Hb; } };
 assemble(true); if(N){ if(!chol(A,N))return 0; back(A,N,r); for(int i=0;i<n;i++)if(id[i]>=0)H[i]=r[id[i]]; }
 int ok=0; vector<R> H1(n),Hb=H?vector<R>(H,H+n):H1; R damp=1,last=1e300,bestm=1e300;
 for(int it=0;it<150;it++){ // Newton, held back where a step made things worse
  for(int l=0;l<m;l++)if(on[l]&&hit[a[l]]){R h=H[a[l]]-H[b[l]]+lift[l],ah=max(fabs(h),1e-9),s;R qq;inv(T+l*M,log(ah),g,qq,s);f[l]=h<0?-qq:qq;if(fabs(h)<1e-9)f[l]=qq*h/1e-9;c[l]=min(qq*s/ah,1e6);c[l]=max(c[l],1e-12);}
  R mis=0; vector<R> bal(n,0.); for(int l=0;l<m;l++)if(on[l]&&hit[a[l]]){bal[a[l]]-=f[l];bal[b[l]]+=f[l];} for(int i=0;i<n;i++)if(id[i]>=0)mis=max(mis,fabs(bal[i]-draw[i])); if(mis<(it<60?1e-9:1e-5)*(1+tot)){ok=1;break;} 
  assemble(false); if(!N){ok=1;break;} if(!chol(A,N))return 0; back(A,N,r); if(mis<bestm){bestm=mis;}if(mis>.9*last)damp=max(it>40?.05:.2,damp*.6);else damp=min(1.,damp*1.25);last=mis; R mv=0; for(int i=0;i<n;i++)if(id[i]>=0){R d=r[id[i]]-H[i];mv=max(mv,fabs(d));H[i]+=damp*d;} if(mv<1e-7){ok=1;break;} }
 for(int l=0;l<m;l++)q[l]=on[l]&&hit[a[l]]?f[l]:0.;
 if(worst>=0&&N&&id[worst]>=0){ assemble(false); if(!chol(A,N))return 0; vector<R> e(N,0.); e[id[worst]]=1; back(A,N,e); for(int i=0;i<n;i++)adj[i]=id[i]>=0?e[id[i]]:0.; for(int l=0;l<m;l++); }
 return cut?0:ok?1:-1; }
