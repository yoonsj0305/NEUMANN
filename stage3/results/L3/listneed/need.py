"""What the unsolved list functions of AR59b need, read off their published definitions (one reader, after the fact, no engine run). python3 need.py
c  a quantity carried along the list besides the element and the result so far (position, running value, count, what was seen)
w  a value taken from elsewhere in the list (element 1, last, length, maximum) used while working on the elements, or saying where or how often to act
b  one of two results chosen by a comparison or property
g  a list or digits made from a single element
l  nothing of these: a fixed rearrangement or fixed numbers, only longer than what was searched"""
import json,re,math,collections
A='../ar59/'
F='''c005 cw,c008 l,c010 cw,c014 l,c015 cw,c019 l,c024 b,c027 b,c028 b,c031 b,c032 wb,c033 l,c035 b,c036 b,c039 wb,c040 wb,c044 l,c047 l,c051 l,c052 l,c053 l,c055 l,c056 l,c057 l,c059 l,c060 l,c063 cw,c068 l,c069 l,c073 c,c074 b,c076 l,
c085 cw,c086 l,c088 b,c089 b,c090 l,c091 l,c092 l,c093 l,c094 l,c096 l,c097 l,c099 b,c101 l,c110 l,c111 cw,c113 wb,c118 cw,c119 b,c123 cw,c124 cw,c125 wb,c129 cw,c130 cw,c131 b,c134 cw,c135 l,c139 wb,c141 cw,c142 g,c143 wb,c147 c,c148 g,c149 w,c150 wg,c151 g,c152 g,
c154 b,c155 c,c158 cb,c159 cb,c160 l,c161 cw,c166 g,c167 b,c168 cwb,c171 c,c172 c,c174 cw,c175 cb,c176 w,c182 cb,c183 cwb,c184 cb,c185 w,c186 wb,c190 wg,c191 g,c194 w,c195 l,c196 l,c197 wb,c199 c,c200 g,c201 wb,c202 cb,c203 cw,c204 wb,c205 b,c206 wb,c207 w,c208 cw,
c209 l,c211 l,c212 l,c214 cw,c215 cw,c216 g,c217 g,c218 wb,c220 wb,c221 b,c222 w,c223 g,c228 cb,c229 cw,c230 wg,c232 w,c233 cb,c235 g,c236 b,c237 cb,c238 wb,c240 wb,c241 b,c242 l,c245 wb,c247 cb,c250 c'''
need=dict(x.split() for x in F.replace('\n','').split(',') if x); R={a:{r['id']:r for r in json.load(open(A+f'lruns/eval_{a}.json'))['rows']} for a in ('FIX','STD','RES','RES_RETAIN')}
no=[i for i in R['RES'] if not any(R[a][i]['verdict']=='VERIFIED' for a in R)]; assert set(no)==set(need),(set(no)^set(need)); print('evaluation tasks 200, solved by no arm',len(no))
c=collections.Counter(need[i] for i in no); print('needs',dict(c.most_common())); f=lambda s:sum(any(x in need[i] for x in s) for i in no)
print('a quantity besides the element: carried or from elsewhere (c or w)',f('cw'),'| choice (b)',f('b'),'| either',f('cwb'),'| made from one element (g)',f('g'),'| only longer (l)',f('l'))
def bits(o): return sum(2*math.floor(math.log2(v+1))+1 for v in o)+2*math.floor(math.log2(len(o)+1))+1
b={}
for i in R['RES']:
    E=json.load(open(A+f'listfn/{i}.json'))['examples'][:16]; b[i]=sum(bits(eval(e['target'])) for e in E)
m=lambda I:sorted(b[i] for i in I)[len(I)//2]; print('bits in the 16 shown outputs, median: unsolved',m(no),'needing c w or b',m([i for i in no if any(x in need[i] for x in 'cwb')]),'| smallest',min(b[i] for i in no))
S=[i for i in R['RES'] if R['RES'][i]['verdict']=='VERIFIED']; K=[i for i in R['RES'] if R['RES_RETAIN'][i]['verdict']=='VERIFIED']; print('kept concepts: solved',len(S),'->',len(K),'new',sorted(set(K)-set(S)),'lost',sorted(set(S)-set(K)))
G=dict(c017='b',c157='b',c188='b')  # the same reading of the solved tasks: all others are fixed rearrangements, fixed arithmetic on each element, or folds of the result itself
print('same reading of the solved: with a tag',len(G),'of',200-len(no)); h=lambda s,d:sum(any(x in v for x in s) for v in d.values())
lo=sum(v=='l' for v in need.values()); print('solved / tasks: no tag',200-len(no)-len(G),'/',200-len(no)-len(G)+lo,'| c w or b',h('cwb',G),'/',h('cwb',G)+h('cwb',need),'| only g 0 /',sum(v=='g' for v in need.values()))
print('of the 9 gained by kept concepts, with a tag',[i for i in sorted(set(K)-set(S)) if i in G])
