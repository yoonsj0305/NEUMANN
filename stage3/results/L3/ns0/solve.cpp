// solve <problems> <guide: net FILE | freq FILE | dl | uni> <schedule> <part> <parts> [v]   prints: group id - seconds size goals steps layer term
// the third column compares with values 17-30 of the problem file; in the sealed test those are zeros and an independent scorer reads the terms
// every arm shares this loop: take the most promising step, undo it exactly, try to close what is left in the bank, and go on from there.
// Only the order comes from the guide: a learned substrate (net), a linear learner (net file with lin=1), step frequencies, description length, or none
#include "core.hpp"
struct Index{vector<uint64_t>hh;Map H;vector<int>nx;vector<uint64_t>bf;int id[LM],e;};
struct Close{Bank B;int K;vector<unique_ptr<Index>>ix;unordered_map<int,int>by;   // one index of the bank per set of known rows, built when first needed
 static inline uint32_t pr(D a,D b){uint64_t h=(uint64_t)(int64_t)a*0x9E3779B97F4A7C15ull^((uint64_t)(int64_t)b+0x7F4A7C15ull)*0xff51afd7ed558ccdull;return (h^h>>29)>>44;}   // 20 bits
 void init(const Obs&O,int k,double until){vector<vector<D>>c(4);for(int i=0;i<4;i++)c[i].assign(O.c[i],O.c[i]+O.m);B.leaves(c,O.m);B.grow(k,until);K=k;}
 Index&index(const Goal&g){int id[LM],e=exact(g,B.m,id),mk=0;for(int k=0;k<e;k++)mk|=1<<id[k];auto it=by.find(mk);if(it!=by.end())return *ix[it->second];by[mk]=ix.size();ix.emplace_back(new Index);auto&I=*ix.back();I.e=e;memcpy(I.id,id,sizeof id);int n=B.v.size();I.hh.resize(n);I.nx.assign(n,-1);I.H.init(n);I.bf.assign(1<<14,0);D w[LM];
  for(int i=0;i<n;i++){for(int k=0;k<e;k++)w[k]=B.v[i].a[id[k]];uint64_t h=I.hh[i]=hv(w,e);uint32_t b=pr(w[e-1],w[e-2]);I.bf[b>>6]|=1ull<<(b&63);int j=I.H.get(h);if(j<0)I.H.put(h,i);else{int c=0;while(I.nx[j]>=0&&c++<6)j=I.nx[j];if(I.nx[j]<0)I.nx[j]=i;}}return I;}
 TP go(const Goal&g,double until,int&size){int m=B.m;Index&I=index(g);const int e=I.e,*id=I.id,n=B.v.size();TP best;int bs=99;size=99;D w[LM];alignas(64) D z[LM];const int p=id[e-1],q=id[e-2];
  auto in=[&](const D*z){for(int k=0;k<m;k++)if(!(z[k]>=g.lo[k]&&z[k]<=g.hi[k]))return false;return true;};
  for(int k=0;k<e;k++)w[k]=g.lo[id[k]];for(int j=I.H.get(hv(w,e));j>=0;j=I.nx[j])if(in(B.v[j].a)){best=tree(B,j);bs=B.sz[j];break;}
  const D tp=g.lo[p],tq=g.lo[q];for(int i=0;i<n;i++){int si=B.sz[i];if(si+1>=bs)break;if((i&255)==0&&cpu()>until)break;const D*a=B.v[i].a;const D ap=a[p],aq=a[q];
   for(int o=0;o<4;o++){D x,y;switch(o){case 0:x=tp-ap;y=tq-aq;if(x<0||y<0)continue;break;case 1:x=ap-tp;y=aq-tq;if(x<0||y<0)continue;break;case 2:x=tp+ap;y=tq+aq;break;default:if(ap<=0||aq<=0)continue;x=tp/ap;y=tq/aq;if(x!=floor(x)||y!=floor(y))continue;}
    uint32_t b=pr(x,y);if(!(I.bf[b>>6]>>(b&63)&1))continue;bool ok=true;for(int k=0;k<e&&ok;k++){D t=g.lo[id[k]],c=a[id[k]];switch(o){case 0:w[k]=t-c;ok=w[k]>=0;break;case 1:w[k]=c-t;ok=w[k]>=0;break;case 2:w[k]=t+c;break;default:ok=c>0;if(ok){w[k]=t/c;ok=w[k]==floor(w[k]);}}}if(!ok)continue;
    for(int j=I.H.get(hv(w,e));j>=0;j=I.nx[j])if(si+B.sz[j]+1<bs){const D*c=B.v[j].a;int op=o==0?ADD:o==3?MUL:SUB;if((o==1?bi(op,a,c,z,m):bi(op,c,a,z,m))&&in(z)){TP A=tree(B,i),C=tree(B,j);best=o==1?mk(op,A,C):mk(op,C,A);bs=si+B.sz[j]+1;break;}}}}
  if(best)size=bs;return best;}};
static TP rebuild(TP t,const vector<short>&acts){for(int i=(int)acts.size()-1;i>=0;i--){int a=acts[i];if(a>=NT_*NQ){t=mk(a-NT_*NQ,t);continue;}auto&d=QQ[a%NQ];auto lf=[&](int l){return mk(-1-l,nullptr);};TP q=d.o<0?mk(d.o,nullptr):d.b<0?mk(d.o,lf(d.a)):mk(d.o,lf(d.a),lf(d.b));switch(a/NQ){case T_ADD:t=mk(ADD,t,q);break;case T_SUBL:t=mk(SUB,t,q);break;case T_SUBR:t=mk(SUB,q,t);break;case T_MUL:t=mk(MUL,t,q);break;case T_DIVL:t=mk(DIV,t,q);break;case T_DIVR:t=mk(DIV,q,t);break;case T_MAX:t=mk(MAX,t,q);break;default:t=mk(MIN,t,q);}}return t;}
static bool holds(const Obs&O,const TP&t,const D*y){for(int i=0;i<O.m;i++){D e[4]={O.c[0][i],O.c[1][i],O.c[2][i],O.c[3][i]},r;if(!ev(t,e,r)||r!=y[i])return false;}return true;}
static double dlg(const Goal&g,int m){D s[LM];int n=0;double b=0;for(int i=0;i<m;i++){if(g.lo[i]!=g.hi[i])continue;bool d=false;for(int k=0;k<n;k++)if(s[k]==g.lo[i]){d=true;break;}if(!d){s[n++]=g.lo[i];b+=2*floor(log2(g.lo[i]+1))+1;}else b+=1;}return b;}
struct Res{int right=0;double t=0;int size=0;TP term;int layer=0;long goals=0;int depth=0;};
struct Guide{int kind;Net net;vector<float>f;};
struct Node{Goal g;int l;float s;vector<short>a;vector<pair<float,short>>c;int at=0,sorted=0;};     // an opened goal and its steps, best first, taken one at a time
static Res solve(const Prob&p,Guide&G,int K,double budget,int maxd=6){Res R;double t0=cpu(),end=t0+budget;struct Lay{Layer L;Obs O;Close C;bool ok;};unique_ptr<Lay>Y[2];deque<Node>pool;unordered_set<uint64_t>seen;priority_queue<pair<float,int>>Q;
 static float F[13*NF],Z[NA];
 auto next=[&](int i){Node&n=pool[i];if(n.at>=n.sorted&&n.sorted<(int)n.c.size()){int e=min((int)n.c.size(),n.sorted+(n.sorted?128:24));partial_sort(n.c.begin()+n.sorted,n.c.begin()+e,n.c.end(),greater<>());n.sorted=e;}if(n.at<(int)n.c.size())Q.push({n.c[n.at].first,i});};
 auto visit=[&](Node&&nn)->bool{Lay&A=*Y[nn.l];auto&O=A.O;if(!A.ok){A.C.init(O,K,end);A.ok=true;}R.goals++;int sz;TP t=A.C.go(nn.g,end,sz);if(t){TP w=rebuild(t,nn.a);if(holds(O,w,A.L.y.data())){R.term=w;R.layer=nn.l;R.size=ops(w)+nn.l;R.depth=nn.a.size();return true;}}
  if((int)nn.a.size()>=maxd)return false;pool.push_back(move(nn));Node&n=pool.back();
  if(G.kind==0){int hs[8];Goal g0;const Goal*g=&n.g;if(G.net.hist){memset(&g0,0,sizeof g0);for(int i=0;i<O.m;i++)g0.lo[i]=g0.hi[i]=A.L.y[i];g=&g0;for(size_t i=0;i<n.a.size();i++)hs[i]=n.a[i];}feats(O,*g,F);G.net.run(F,O.m,Z,hs,G.net.hist?n.a.size():0);float M=-1e9;for(int i=0;i<NA;i++)M=max(M,Z[i]);double s=0;for(int i=0;i<NA;i++)s+=exp(Z[i]-M);float ls=M+log(s);for(int i=0;i<NA;i++)Z[i]-=ls;}
  else if(G.kind==1)memcpy(Z,G.f.data(),4*NA);else if(G.kind==3)for(int a=0;a<NA;a++)Z[a]=-6.5f-1e-4f*(a>=NT_*NQ?0:a%NQ);
  n.c.reserve(NA);for(int a=0;a<NA;a++){if(a<NT_*NQ&&(!O.ok[a%NQ]||O.same[a%NQ]!=a%NQ))continue;float s;if(G.kind==2){Goal r;if(!step(O,n.g,a,r))continue;s=-(float)(dlg(r,O.m)+9.4*(n.a.size()+1)+n.l);}else s=n.s+Z[a];n.c.push_back({s,(short)a});}next(pool.size()-1);return false;};
 bool done=false;for(int l=0;l<2&&!done;l++){Y[l].reset(new Lay);auto&A=*Y[l];A.ok=false;if(!layer(p,l,A.L))break;auto&O=A.O;memset(&O,0,sizeof O);O.m=A.L.m;for(int k=0;k<4;k++)for(int i=0;i<O.m;i++)O.c[k][i]=A.L.c[k][i];O.fill();Node n;memset(&n.g,0,sizeof n.g);for(int i=0;i<O.m;i++)n.g.lo[i]=n.g.hi[i]=A.L.y[i];n.l=l;n.s=l?-0.7f:0;done=visit(move(n));if(cpu()>end)break;}
 while(!done&&!Q.empty()&&cpu()<end){auto[s,i]=Q.top();Q.pop();Node&n=pool[i];int a=n.c[n.at++].second;Node r;memset(&r.g,0,sizeof r.g);auto&O=Y[n.l]->O;int id[LM];bool ok=step(O,n.g,a,r.g)&&exact(r.g,O.m,id)>=5&&seen.insert(gh(r.g,O.m)*2+n.l).second;if(ok){r.l=n.l;r.s=s;r.a=n.a;r.a.push_back(a);}next(i);if(ok)done=visit(move(r));}
 R.t=cpu()-t0;if(R.term)R.right=check(p,R.layer,R.term)?1:-1;return R;}
#ifndef NOMAIN
// closing banks and the seconds given to each, e.g. 2:0.02,3:0.48 ; the clock of a problem runs over all of them
int main(int c,char**a){auto P=load(a[1]);Guide G;string g=a[2];int k=3;if(g=="net"){G.kind=0;if(!G.net.load(a[k++]))return 1;}else if(g=="freq"){G.kind=1;ifstream f(a[k++]);G.f.resize(NA);for(auto&x:G.f)f>>x;}else G.kind=g=="dl"?2:3;
 vector<pair<int,double>>S;string s=a[k++];for(size_t i=0;i<s.size();){size_t j=s.find(',',i);if(j==string::npos)j=s.size();string q=s.substr(i,j-i);S.push_back({q[0]-'0',atof(q.c_str()+2)});i=j+1;}int part=atoi(a[k++]),parts=atoi(a[k++]);bool v=c>k;double B=0;for(auto&x:S)B+=x.second;
 int n=0,r=0,w=0;double t=0;vector<double>grid={.001,.002,.005,.01,.02,.05,.1,.2,.5,1,2,5,10};vector<int>gr(grid.size());for(size_t i=0;i<P.size();i++){if((int)(i%parts)!=part)continue;Res x;double u=0;long gl=0;for(auto&z:S){x=solve(P[i],G,z.first,z.second);u+=x.t;gl+=x.goals;if(x.right)break;}x.t=u;x.goals=gl;n++;r+=x.right>0;w+=x.right<0;t+=x.t;for(size_t j=0;j<grid.size();j++)gr[j]+=x.right>0&&x.t<=grid[j];if(v)printf("%s %s %d %.6f %d %ld %d %d %s\n",P[i].g.c_str(),P[i].id.c_str(),x.right,x.t,x.size,x.goals,x.depth,x.layer,x.term?str(x.term).c_str():"-");}
 fprintf(stderr,"%-4s %s n %d right %d (%.1f%%) wrong %d cpu %.1f ms |",g.c_str(),s.c_str(),n,r,100.*r/n,w,1e3*t/n);for(size_t j=0;j<grid.size()&&grid[j]<=B*1.001;j++)fprintf(stderr," %g:%.1f",grid[j]*1e3,100.*gr[j]/n);fprintf(stderr,"\n");}
#endif
