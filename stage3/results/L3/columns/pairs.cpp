// used data: are two problems pieces of one column? K(2m+p)=y1, K(2m+1-p)=y2 on 16 shown terms each; the merged table must obey a short law (<=2 operations over x, three lags, K(half x), K(half x +-1)) that no single piece needs
#include <bits/stdc++.h>
using namespace std; typedef long long ll; typedef __int128 L; const ll M=1000000000000000LL;
struct T{string id;ll off;int r,a;ll v[30];};
static inline ll bi(int o,ll a,ll b){if(a<0||b<0)return -1;L r;switch(o){case 0:r=(L)a+b;break;case 1:r=a>b?a-b:0;break;case 2:r=b>a?b-a:0;break;case 3:r=(L)a*b;break;case 4:if(!b)return -1;r=a/b;break;case 5:if(!b)return -1;r=a%b;break;case 6:r=max(a,b);break;default:r=min(a,b);}return r>M?-1:(ll)r;}
static inline ll un(int o,ll a){if(a<0)return -1;if(!o)return a;if(o==1)return a+1;if(o==2)return a?a-1:0;if(o==3)return 2*a;return a/2;}
const char*lfn[]={"x","r1","r2","r3","K(x/2)","K(x/2-1)","K(x/2+1)"},*Bn[]={"add","sub","rsub","mul","div","mod","max","min"},*Un[]={"","inc","dec","dbl","half"};
int main(int c,char**v){ int part=atoi(v[1]),of=atoi(v[2]); ifstream g("targets.txt"); int m; g>>m; vector<T> t(m); for(auto&q:t){g>>q.id>>q.off>>q.r>>q.a;for(auto&z:q.v)g>>z;}
 long pairs=0;
 for(int i=0;i<m;i++) if(i%of==part) for(int j=0;j<m;j++) if(i!=j&&!(t[i].r&&t[j].r)){ T&A=t[i],&B=t[j]; if(A.v[15]<0||B.v[15]<0) continue;
  for(int sh=-1;sh<=1;sh++){ // K at index 2k: A.v[k]; at 2k+1: B.v[k+sh]; first index base0
   ll K[62]; int n=0; int k0=sh<0?1:0; for(int k=k0;k<30;k++){int q=k+sh; if(q<0||q>=30)break; K[n++]=A.v[k];K[n++]=B.v[q];} int shown=2*(16-k0-(sh>0?sh:0)); 
   bool comp=n>=shown; for(int z=1;z<shown&&comp;z++){ ll a=min(K[z],K[z-1]),b=max(K[z],K[z-1]); if(a<0||b>4*a+32) comp=false; } if(!comp) continue;   // neighbours of comparable size only (a limit of this probe)
   for(int b0=0;b0<3;b0++){ ll base=b0; pairs++; // index of first cell
    int lo=0; while((base+lo)/2-1<base) lo++; if(lo<3) lo=3; if(shown-lo<16) continue; if((base+lo)/2+1-base>=shown) continue;
    ll lf[7][62]; bool bad=false; for(int z=lo;z<n;z++){ll x=base+z; ll h=x/2-base; lf[0][z]=x;lf[1][z]=K[z-1];lf[2][z]=K[z-2];lf[3][z]=K[z-3];lf[4][z]=h>=0?K[h]:-1;lf[5][z]=h>=1?K[h-1]:-1;lf[6][z]=K[h+1];}
    auto good=[&](auto fn,int size,const string&nm){ for(int z=lo;z<shown;z++) if(fn(z)!=K[z]) return; bool r=true; for(int z=shown;z<n;z++) if(fn(z)!=K[z]) r=false; set<ll> d(K+lo,K+shown); if(d.size()<6) return; printf("%s %d %s %d sh %d base %d size %d %s %s\n",A.id.c_str(),A.a,B.id.c_str(),B.a,sh,b0,size,nm.c_str(),r?"RIGHT":"wrong"); };
    for(int a=0;a<7;a++){ for(int o=0;o<8;o++) for(int b=0;b<7;b++){ if(a==b) continue; if((o==0||o==3||o>5||o==2)&&b<a) continue; ll w0=bi(o,lf[a][lo],lf[b][lo]),w1=bi(o,lf[a][lo+1],lf[b][lo+1]); if(w0<0||w1<0) continue;
      for(int u=0;u<5;u++) if(un(u,w0)==K[lo]&&un(u,w1)==K[lo+1]) good([&](int z){return un(u,bi(o,lf[a][z],lf[b][z]));},1+(u>0),string(Un[u])+"("+Bn[o]+"("+lfn[a]+","+lfn[b]+"))");
      for(int o2=0;o2<8;o2++) for(int d=0;d<7;d++) if(bi(o2,w0,lf[d][lo])==K[lo]&&bi(o2,w1,lf[d][lo+1])==K[lo+1]) good([&](int z){return bi(o2,bi(o,lf[a][z],lf[b][z]),lf[d][z]);},2,string(Bn[o2])+"("+Bn[o]+"("+lfn[a]+","+lfn[b]+"),"+lfn[d]+")"); } }
   } } }
 fprintf(stderr,"tables %ld\n",pairs);
}
