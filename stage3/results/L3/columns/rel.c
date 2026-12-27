/* for each ordered pair (A,B) of tables on common n: terms of <=2 operations over {x,r1,r2,r3 of B, z=A(n)} that contain z and equal B(n) on the shown part; prints canonical first match per shape */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef long long ll; typedef __int128 L;
#define BAD (-1)
static const ll M=1000000000000000LL; static const char*U[]={"inc","dec","dbl","half","sq"},*Bn[]={"add","sub","mul","div","mod","max","min"};
static ll un(int o,ll a){ if(a<0)return BAD; L r; switch(o){case 0:r=(L)a+1;break;case 1:r=a>0?a-1:0;break;case 2:r=(L)2*a;break;case 3:r=a/2;break;default:r=(L)a*a;} return r>M?BAD:(ll)r;}
static ll bi(int o,ll a,ll b){ if(a<0||b<0)return BAD; L r; switch(o){case 0:r=(L)a+b;break;case 1:r=a>b?a-b:0;break;case 2:r=(L)a*b;break;case 3:if(!b)return BAD;r=a/b;break;case 4:if(!b)return BAD;r=a%b;break;case 5:r=a>b?a:b;break;default:r=a<b?a:b;} return r>M?BAD:(ll)r;}
#define K 13
static const char*Lf[]={"x","r1","r2","r3","z"};
int main(int c,char**v){ /* stdin: N then per table: off, 16 values */
 int N; scanf("%d",&N); ll (*T)[16]=malloc(sizeof(ll[16])*N); ll*off=malloc(8*N); for(int i=0;i<N;i++){scanf("%lld",off+i);for(int j=0;j<16;j++)scanf("%lld",&T[i][j]);}
 for(int b=0;b<N;b++){ for(int a=0;a<N;a++) if(a!=b){ ll lf[5][K],y[K]; int n=0; for(int j=3;j<16;j++){ ll x=off[b]+j; ll ja=x-off[a]; if(ja<0||ja>15) continue; lf[0][n]=x;lf[1][n]=T[b][j-1];lf[2][n]=T[b][j-2];lf[3][n]=T[b][j-3];lf[4][n]=T[a][ja];y[n]=T[b][j];n++;}
  if(n<10) continue; int same=1; for(int i=1;i<n;i++) if(lf[4][i]!=lf[4][0]) same=0; if(same) continue;
  /* level 1 */ static ll l1[400][K]; static char nm[400][24]; static int hz[400]; int m=0;
  for(int i=0;i<5;i++){ for(int o=0;o<5;o++){ int ok=1; for(int k=0;k<n&&ok;k++){ l1[m][k]=un(o,lf[i][k]); if(l1[m][k]<0) ok=0;} if(ok){sprintf(nm[m],"%s(%s)",U[o],Lf[i]);hz[m]=i==4;m++;} }
   for(int j=0;j<5;j++) for(int o=0;o<7;o++){ if((o==0||o==2||o>4)&&j<i) continue; if(i==j) continue; int ok=1; for(int k=0;k<n&&ok;k++){ l1[m][k]=bi(o,lf[i][k],lf[j][k]); if(l1[m][k]<0) ok=0;} if(ok){sprintf(nm[m],"%s(%s,%s)",Bn[o],Lf[i],Lf[j]);hz[m]=(i==4||j==4);m++;} } }
  int f=0; if(!memcmp(lf[4],y,n*8)){printf("%d %d 0 z\n",a,b);continue;}
  for(int i=0;i<m;i++) if(hz[i]&&!memcmp(l1[i],y,n*8)){printf("%d %d 1 %s\n",a,b,nm[i]);f++;}
  if(f) continue;
  for(int i=0;i<m;i++){ if(hz[i]) for(int o=0;o<5;o++){int k=0; while(k<n&&un(o,l1[i][k])==y[k])k++; if(k==n){printf("%d %d 2 %s(%s)\n",a,b,U[o],nm[i]);f++;}}
   for(int j=0;j<5;j++) if(hz[i]||j==4) for(int o=0;o<7;o++){ int k=0; while(k<n&&bi(o,l1[i][k],lf[j][k])==y[k])k++; if(k==n){printf("%d %d 2 %s(%s,%s)\n",a,b,Bn[o],nm[i],Lf[j]);f++;}
     if(o==1||o==3||o==4){k=0; while(k<n&&bi(o,lf[j][k],l1[i][k])==y[k])k++; if(k==n){printf("%d %d 2 %s(%s,%s)\n",a,b,Bn[o],Lf[j],nm[i]);f++;}} } }
 }} return 0;}
