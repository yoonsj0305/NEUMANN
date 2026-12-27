/* Self-made problems for the neural part of the prototype: random terms over the engine's own 12 operations (and the concepts the learner has verified), run as sequences.
   No knowledge of the evaluation worlds: every operation, leaf and size is drawn uniformly; a sequence is kept if it stays defined and takes >= 5 values.
   target 0: a connected part of 2-3 nodes with at most two holes (a sub-structure), 1: the whole term. Tokens are prefix order: 0-11 operations, 12-15 leaves, 16-17 holes, 18+ concepts, 63 pad. */
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#define BND 1000000000000000LL
#define PAD 63
typedef int64_t I;
typedef struct{int op,a,b;}N;                         /* op as token; children index or -1 */
static __thread uint64_t S;
static inline uint32_t rnd(void){S^=S<<13;S^=S>>7;S^=S<<17;return (uint32_t)(S>>32);}
static inline int R(int n){return (int)(((uint64_t)rnd()*n)>>32);}
static int nc; static int car[40],clen[40],cbody[40][64]; /* concept bodies: postfix, 0-11 operations, 12-15 leaves, 16-17 holes */
static inline int ap(int o,I x,I y,I*r){I v;switch(o){case 0:v=x+1;break;case 1:v=x>0?x-1:0;break;case 2:v=2*x;break;case 3:v=x>>1;break;
 case 4:{__int128 q=(__int128)x*x;if(q>BND)return 0;v=(I)q;break;}case 5:v=x+y;break;case 6:v=x>y?x-y:0;break;case 7:{__int128 q=(__int128)x*y;if(q>BND)return 0;v=(I)q;break;}
 case 8:if(!y)return 0;v=x/y;break;case 9:if(!y)return 0;v=x%y;break;case 10:v=x>y?x:y;break;default:v=x<y?x:y;}if(v>BND)return 0;*r=v;return 1;}
static int ar(int t){return t<5?1:t<12?2:t<18?0:car[t-18];}
static int ev(N*T,int i,const I*L,I*r){int t=T[i].op;if(t>=12&&t<16){*r=L[t-12];return 1;}I x=0,y=0;int n=ar(t);if(n>0&&!ev(T,T[i].a,L,&x))return 0;if(n>1&&!ev(T,T[i].b,L,&y))return 0;
 if(t<12)return ap(t,x,y,r);I st[64];int s=0,c=t-18;for(int k=0;k<clen[c];k++){int o=cbody[c][k];if(o<12){if(o<5){if(!ap(o,st[s-1],0,&st[s-1]))return 0;}else{if(!ap(o,st[s-2],st[s-1],&st[s-2]))return 0;s--;}}else st[s++]=o<16?L[o-12]:o==16?x:y;}*r=st[0];return 1;}
static int mk(N*T,int*n,int k){int i=(*n)++;if(k==0){int z=0;for(int c=0;c<nc;c++)z+=car[c]==0;int q=R(4+(z?1:0));if(q==4){q=R(z);for(int c=0;c<nc;c++)if(car[c]==0&&q--==0){T[i]=(N){18+c,-1,-1};return i;}}T[i]=(N){12+q,-1,-1};return i;}
 int t;if(nc&&R(2)){int c;int z=0;for(c=0;c<nc;c++)z+=car[c]>0;if(!z)t=R(12);else{int q=R(z);for(c=0;c<nc;c++)if(car[c]>0&&q--==0)break;t=18+c;}}else t=R(12);
 T[i].op=t;T[i].a=T[i].b=-1;if(ar(t)==1){T[i].a=mk(T,n,k-1);}else{int l=R(k);int a=mk(T,n,l);int b=mk(T,n,k-1-l);T[i].a=a;T[i].b=b;}return i;}
static int same(N*T,int i,int j){if(T[i].op!=T[j].op)return 0;int n=ar(T[i].op);return n==0||(same(T,T[i].a,T[j].a)&&(n<2||same(T,T[i].b,T[j].b)));}
static int wr(N*T,int i,const char*in,int*h,int*nh,int*out,int*p,int whole){ /* prefix of the chosen part; children outside it become holes */
 int t=T[i].op;if(!whole&&!in[i]){for(int q=0;q<*nh;q++)if(same(T,h[q],i)){out[(*p)++]=16+q;return 1;}if(*nh==2)return 0;h[*nh]=i;out[(*p)++]=16+(*nh)++;return 1;}
 out[(*p)++]=t;int n=ar(t);if(n>0&&!wr(T,T[i].a,in,h,nh,out,p,whole))return 0;if(n>1&&!wr(T,T[i].b,in,h,nh,out,p,whole))return 0;return 1;}
void set_lib(int n,const int*a,const int*l,const int*b){nc=n;for(int i=0;i<n;i++){car[i]=a[i];clen[i]=l[i];memcpy(cbody[i],b+64*i,64*sizeof(int));}}
/* rows: B x 13 x 5 (x r1 r2 r3 y); tok: B x maxlen; hid: B, index of a sample's hidden generator (unused) */
long gen(uint64_t seed,int B,int kmin,int kmax,int target,int maxlen,I*rows,int32_t*tok){S=seed*0x9E3779B97F4A7C15ULL+88172645463325252ULL;for(int i=0;i<20;i++)rnd();long tried=0;
 for(int b=0;b<B;){tried++;N T[64];int n=0;mk(T,&n,kmin+R(kmax-kmin+1));I v[16];for(int i=0;i<3;i++)v[i]=R(6);int off=R(2),ok=1;
  for(int m=3;m<16&&ok;m++){I L[4]={off+m,v[m-1],v[m-2],v[m-3]};ok=ev(T,0,L,&v[m]);}if(!ok)continue;int d=0;for(int i=0;i<16;i++){int q=1;for(int j=0;j<i;j++)if(v[j]==v[i]){q=0;break;}d+=q;}if(d<5)continue;
  int out[64],p=0,nh=0,h[2];
  if(target){wr(T,0,0,h,&nh,out,&p,1);if(p>maxlen)continue;}
  else{int I_[64],z=0;for(int i=0;i<n;i++)if(ar(T[i].op)>0)I_[z++]=i;int good=0;for(int tr=0;tr<6&&!good;tr++){char in[64]={0};int u=I_[R(z)],w=1,want=2+R(2);in[u]=1;int F[64],f=0;
    if(T[u].a>=0)F[f++]=T[u].a;if(T[u].b>=0)F[f++]=T[u].b;while(f){int q=R(f),c=F[q];F[q]=F[--f];if(ar(T[c].op)>0){if(w<want){in[c]=1;w++;if(T[c].a>=0)F[f++]=T[c].a;if(T[c].b>=0)F[f++]=T[c].b;}}else if(R(2))in[c]=1;}
    if(w<2&&T[u].op<18)continue;if(w<2)continue;p=0;nh=0;good=wr(T,u,in,h,&nh,out,&p,0)&&p<=maxlen;}if(!good)continue;}
  for(int i=0;i<maxlen;i++)tok[b*maxlen+i]=i<p?out[i]:PAD;
  for(int m=3;m<16;m++){I*r=rows+(b*13+m-3)*5;r[0]=off+m;r[1]=v[m-1];r[2]=v[m-2];r[3]=v[m-3];r[4]=v[m];}b++;}
 return tried;}
