"""eng/old.inc from the frozen old engine: the same leaves, operations and equivalence, plus (1) kept laws as one more kind of list operation, (2) a note of the laws that explain only some of the examples."""
s=open("eng/old_original.inc").read()
def r(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a[:70]); s=s.replace(a,b)
r("bool un(int o,const Val&a,Val&r){ r.v.clear();","bool lawrun(int k,const vector<I>&x,vector<I>&o); vector<int> EXTRA;\nbool un(int o,const Val&a,Val&r){ r.v.clear(); if(o>=100){if(a.k!=-2)return false;r.k=-2;return lawrun(o-100,a.v,r.v)&&(int)r.v.size()<=BL;}")
r("return string(UN[t.o])+","return (t.o>=100?\"law\"+to_string(t.o-100):string(UN[t.o]))+")
r("struct Res{int t,base;int sz;};","struct Res{int t,base;int sz;}; struct Part_{U m;int t,rank,sz;}; vector<Part_> parts; vector<int> hits; int allv; bool keepparts=false;")
r("cnt++; if(!F)return hs(v)==ht?0:-1;","cnt++; if(!F){ if(keepparts){U m=0;int c=0;for(int e=0;e<NS;e++)if(v[e].k==-2&&v[e].v==Y[e]){m|=1ULL<<e;hits[e]++;c++;}allv++; if(c>=2&&c<NS&&parts.size()<3000&&pm.insert(m).second)parts.push_back({m,t,(int)cnt,cs});} return hs(v)==ht?0:-1;}")
r("Vec tgt(NS);","Vec tgt(NS); set<U> pm; int cs=0; parts.clear(); hits.assign(NS,0); allv=0; vector<int> uo; for(int o=0;o<18;o++)uo.push_back(o); for(int o:EXTRA)uo.push_back(o);")
r("for(int s=1;;s++){ auto put","for(int s=1;;s++){ cs=s; auto put")
r("for(int o=0;o<18;o++){bool ok=true;for(int p=0;p<P;p++){if(pv[i][p].k==-1||!un(","for(int o:uo){if(o>=100&&s>2)break;bool ok=true;for(int p=0;p<P;p++){if(pv[i][p].k==-1||!un(")
s=s.replace("X[e],o)&&o==Y[e]","X[e],o)&&o==Y[e]")
open("eng/old.inc","w").write("// COPY of mid1/oldfold.cpp for stage3/remainder; the original is frozen. Made by make_old.py.\n"+s)
