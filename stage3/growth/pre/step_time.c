// How long is ONE gradient (states and all sensitivities, RK4) of the kind of model HDI fits? A clock only: known equations are integrated once and nothing is fitted.
// gcc -O3 -march=native step_time.c -o /tmp/step_time -lm && /tmp/step_time
#include <stdio.h>
#include <time.h>
#include <math.h>
#include <string.h>
#define MAXN 3
#define MAXP 40
typedef double D;
static int n,m,deg2[20][3],P; static D c[3][20];
static void mono(const D*x,D*f,D df[20][3]){ for(int k=0;k<m;k++){D v=1;for(int i=0;i<n;i++)for(int e=0;e<deg2[k][i];e++)v*=x[i];f[k]=v;for(int j=0;j<n;j++){if(!deg2[k][j]){df[k][j]=0;continue;}D w=deg2[k][j];for(int i=0;i<n;i++)for(int e=0;e<deg2[k][i]-(i==j);e++)w*=x[i];df[k][j]=w;}} }
static void rhs(const D*x,const D S[3][MAXP],D*dx,D dS[3][MAXP]){ D f[20],df[20][3],J[3][3];mono(x,f,df); for(int i=0;i<n;i++){D s=0;for(int k=0;k<m;k++)s+=c[i][k]*f[k];dx[i]=s;for(int j=0;j<n;j++){s=0;for(int k=0;k<m;k++)s+=c[i][k]*df[k][j];J[i][j]=s;}}
 for(int i=0;i<n;i++){for(int p=0;p<P;p++){D s=0;for(int j=0;j<n;j++)s+=J[i][j]*S[j][p];dS[i][p]=s;}for(int k=0;k<m;k++)dS[i][n+i*m+k]+=f[k];} }
static D run(D*x0,D h,int steps){ D x[3],S[3][MAXP]={{0}},k[4][3],K[4][3][MAXP],y[3],Y[3][MAXP],s=0;memcpy(x,x0,sizeof x);for(int i=0;i<n;i++)S[i][i]=1; const D a[4]={0,.5,.5,1},b[4]={1./6,1./3,1./3,1./6};
 for(int t=0;t<steps;t++){ for(int q=0;q<4;q++){ for(int i=0;i<n;i++){y[i]=x[i]+(q?a[q]*h*k[q-1][i]:0);for(int p=0;p<P;p++)Y[i][p]=S[i][p]+(q?a[q]*h*K[q-1][i][p]:0);} rhs(y,Y,k[q],K[q]); } for(int q=0;q<4;q++)for(int i=0;i<n;i++){x[i]+=b[q]*h*k[q][i];for(int p=0;p<P;p++)S[i][p]+=b[q]*h*K[q][i][p];} s+=x[0]+S[0][P-1]; } return s; }
static int mon(int d){ m=0;int e[3];for(int t=0;t<=d;t++)for(e[0]=t;e[0]>=0;e[0]--)for(e[1]=t-e[0];e[1]>=0;e[1]--){e[2]=t-e[0]-e[1];if(n==2&&e[2])continue;for(int i=0;i<3;i++)deg2[m][i]=e[i];m++;}return m; }
static void set(int i,int a,int b,int d,D v){for(int k=0;k<m;k++)if(deg2[k][0]==a&&deg2[k][1]==b&&deg2[k][2]==d)c[i][k]=v;}
static double now(){struct timespec t;clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t);return t.tv_sec+t.tv_nsec*1e-9;}
int main(){ volatile D sink=0; 
 for(int z=0;z<2;z++){ memset(c,0,sizeof c); D x[3]={1,1,1},h;int st; if(!z){n=2;mon(3);set(0,0,0,0,.5);set(0,1,0,0,1);set(0,0,1,0,-1);set(0,3,0,0,-1./3);set(1,0,0,0,.056);set(1,1,0,0,.08);set(1,0,1,0,-.064);h=.25;st=468;} else {n=3;mon(2);set(0,1,0,0,-10);set(0,0,1,0,10);set(1,1,0,0,28);set(1,1,0,1,-1);set(1,0,1,0,-1);set(2,1,1,0,1);set(2,0,0,1,-8./3);h=.01;st=300;}
  P=n+n*m; int R=2000; double t=now(); for(int r=0;r<R;r++){x[0]=1+1e-6*r;sink+=run(x,h,st);} t=(now()-t)/R; printf("%s: %d numbers to fit, %d steps, one gradient %.3f ms | one start as in the code (50,000 + 25,000 gradients) %.0f s\n",z?"3 variables, degree 2 (Lorenz)":"2 variables, degree 3 (FitzHugh-Nagumo)",P,st,t*1e3,t*75000); } }
