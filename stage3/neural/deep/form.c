/* Forming relations by striking out. A relation asks: is there anyone on that side of me with whom ... holds? Whatever pair of kinds is seen around an element for which the answer must be no cannot belong to it.
   What is left is the widest relation the evidence allows. Nothing is guessed; only which few properties of the two may be looked at is tried in turn. */
#include <stdint.h>
#include <string.h>
static uint32_t st[1<<17],now;
#define KEY(q,m) ((q)&(m))
/* pairs: key = me | other<<8 | same<<16, elem, side. out: for every (side,mask) a row over elements */
void strike(int np,const int32_t*key,const int32_t*el,const uint8_t*sd,int ne,const uint8_t*no,int nm,const int32_t*mask,const uint8_t*ms,uint8_t*out){
  memset(out,0,(size_t)nm*ne);
  for(int m=0;m<nm;m++){ int k=mask[m],s=ms[m]; now++; uint8_t*o=out+(size_t)m*ne;
    for(int p=0;p<np;p++) if(sd[p]==s&&no[el[p]]) st[KEY(key[p],k)]=now;
    for(int p=0;p<np;p++) if(sd[p]==s&&st[KEY(key[p],k)]!=now) o[el[p]]=1; }}
void table(int np,const int32_t*key,const int32_t*el,const uint8_t*sd,const uint8_t*no,int mask,int s,uint8_t*rel){   /* the relation itself, 256*256: [me][other] */
  now++; for(int p=0;p<np;p++) if(sd[p]==s&&no[el[p]]) st[KEY(key[p],mask)]=now;
  for(int i=0;i<256;i++) for(int j=0;j<256;j++) rel[i*256+j]=st[KEY(i|j<<8|(((i>>2&3)==(j>>2&3))<<16),mask)]!=now; }
/* orders: is `who is written first` a function of the masked pair? returns 1 and the table (unseen kinds: dflt) */
static uint32_t s1[1<<16],s0[1<<16],nw;
int orders(int np,const int32_t*key,const uint8_t*first,int nm,const int32_t*mask,uint8_t*ok){ int n=0;
  for(int m=0;m<nm;m++){ int k=mask[m]; nw++; ok[m]=1; for(int p=0;p<np;p++){ int q=KEY(key[p],k); if(first[p]) s1[q]=nw; else s0[q]=nw; if(s1[q]==nw&&s0[q]==nw){ ok[m]=0; break; } } n+=ok[m]; } return n; }
void ordtable(int np,const int32_t*key,const uint8_t*first,int mask,int dflt,uint8_t*ord){ nw++; for(int p=0;p<np;p++){ int q=KEY(key[p],mask); if(first[p]) s1[q]=nw; else s0[q]=nw; }
  for(int i=0;i<256;i++) for(int j=0;j<256;j++){ int q=KEY(i|j<<8,mask); ord[i*256+j]=s1[q]==nw?1:s0[q]==nw?0:dflt; } }
