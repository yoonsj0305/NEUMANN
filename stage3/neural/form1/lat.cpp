// the frozen NS-0 loop (frequency order, no network) as a library; the only addition is that a formed state can be one more leaf
#include "solve.hpp"
static Guide G;
extern "C" int init_(const char*freq){G.kind=1;ifstream f(freq);G.f.resize(NA);for(auto&x:G.f)f>>x;return (int)G.f.size();}
// returns size of the law (0: none); out: the law; info: layer, goals ; t: CPU seconds used
extern "C" int solve_(const double*v,int off,const double*latent,int K,double budget,char*out,int*layer_,double*t){Prob p;p.off=off;p.v.assign(v,v+16);p.v.resize(30);LATENT=latent;Res r=solve(p,G,K,budget);LATENT=nullptr;*t=r.t;*layer_=r.layer;if(!r.term)return 0;string s=str(r.term);if(s.size()>900)return 0;strcpy(out,s.c_str());return r.size+1;}
