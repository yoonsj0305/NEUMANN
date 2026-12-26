/* open explanations: outside steps o [hole] o a known program. Only what the states and the shelf already hold is used. */
// every outside step of a state that is possible: steps and new states; the same state twice is one
int kids(int si,int minp,int nog,int*st,int*id,int cap){ int n=0; for(int s=0;s<NSX&&n<cap;s++){ if(s>=NU&&s<2*NU) continue; if(s<NU&&(s>=13+nru||ban[s])) continue; if(s>=2*NU&&(s-2*NU)%NG>=nog) continue; nstep++; int c=peel(si,s,minp); if(c<0) continue; int dup=S[c].h==S[si].h; for(int j=n-1;j>=0&&!dup;j--) dup=S[id[j]].h==S[c].h; if(dup){ drop(c); continue; } thin(c); st[n]=s; id[n++]=c; } return n; }
// what the hole must do if program b of the shelf comes before it. -1: impossible (one question, two answers; or more is written than twice what is read)
static int hole1(const Bo*s,const int*o0,int b,int minp,I*U,I*Y,int*w2){ static I set_[W][SETCAP]; static int cn[W]; static I key[W]; int k=0; const I*r=R+(size_t)b*W; static int slot[1024]; static int stamp[1024],now=0; now++;
  for(int u=0;u<W;u++){ int c=s->c[u]; if(!c||r[u]<0) continue; const I*v=s->v+o0[u]; uint32_t p=((uint32_t)r[u]*2654435761u)>>22; while(stamp[p]==now&&key[slot[p]]!=r[u]) p=(p+1)&1023; if(stamp[p]!=now){ stamp[p]=now; slot[p]=k; key[k]=r[u]; cn[k]=c; memcpy(set_[k],v,4*c); k++; continue; }
    int q=slot[p],m=0,i=0,j=0; while(i<cn[q]&&j<c){ if(set_[q][i]<v[j]) i++; else if(set_[q][i]>v[j]) j++; else { set_[q][m++]=v[j]; i++; j++; } } if(!m) return -1; cn[q]=m; }
  int n=0,d=0; *w2=0; for(int q=0;q<k;q++){ int L_=2*ln[key[q]],any=0; for(int j=0;j<cn[q]&&!any;j++) any=ln[set_[q][j]]<=L_; if(!any) return -1; if(cn[q]>1){ (*w2)++; continue; } U[n]=key[q]; Y[n]=set_[q][0]; d+=n&&Y[n]!=Y[n-1]; n++; } return n<minp||d<4?-1:n; }
int holes(int si,int kb,int minp,int*which,int*off_,int*wide_,I*U,I*Y,int cap){ Bo*s=thick(si,8); int o0[W],a=0; for(int u=0;u<W;u++){ o0[u]=a; a+=s->c[u]; } int n=0,t=0; if(kb>nr) kb=nr; for(int b=0;b<kb&&n<cap;b++){ int w,k=hole1(s,o0,b,minp,U+t,Y+t,&w); if(k<0) continue; which[n]=b; wide_[n]=w; off_[n++]=t; t+=k; } off_[n]=t; slim(si); return n; }
// what can be seen of one table: NF facts of each question and answer, and how the answer changes when one symbol is added at the end or at the front
#define NQ (NF+10)
static int cpre(I a,I b){ int m=ln[a]<ln[b]?ln[a]:ln[b],i=0; while(i<m&&ar[of[a]+i]==ar[of[b]+i]) i++; return i; }
static int csuf(I a,I b){ int m=ln[a]<ln[b]?ln[a]:ln[b],i=0; while(i<m&&ar[of[a]+ln[a]-1-i]==ar[of[b]+ln[b]-1-i]) i++; return i; }
int nq(){ return NQ; }
void look(const I*U,const I*Y,int n,float*f){ static I at[1<<16]; static int when[1<<16],now=0; now++; for(int i=0;i<n;i++) if(U[i]<(1<<16)){ at[U[i]]=Y[i]; when[U[i]]=now; }
  for(int i=0;i<n;i++){ float*g=f+(size_t)i*NQ; memset(g,0,4*NQ); factsid(U[i],Y[i],g); int l=ln[U[i]]; if(!l||l>8) continue; uint8_t t[16]; memcpy(t,ar+of[U[i]],l); for(int e=0;e<2;e++){ I p=intern(t+e,l-1); if(p<0||p>=(1<<16)||when[p]!=now) continue; I a=at[p],b=Y[i]; float*h=g+NF+5*e; float m=ln[a]>0?ln[a]:1; h[0]=1; h[1]=cpre(a,b)/m; h[2]=csuf(a,b)/m; h[3]=(ln[b]-ln[a])/2.f; h[4]=a==b; } } }
void lookmany(const I*U,const I*Y,const int*o,int n,float*f){ for(int i=0;i<n;i++) look(U+o[i],Y+o[i],o[i+1]-o[i],f+(size_t)o[i]*NQ); }
void bytes_of(uint8_t**a,uint32_t**o,uint8_t**l){ *a=ar; *o=of; *l=ln; }
