import json,os,math
L=[("빈 머리 (매번 초기화)","none__20",0),("깨어만 있음, 8개","L_awake_8__20",169),("깨어만 있음, 16개","L_awake_16__20",309),("깨어만 있음, 32개","L_awake_32__20",572),("깨어만 있음, 64개","L_awake_64__20",1227),("깨어만 있음, 157개","L_awake__20",2560),("**깨어 있고 잠도 잠, 157개**","L_sleep__20",3484),("위에서 신경망만 뺌","L_sleep_nonet_20",3484),("단순 기억 (만난 법칙을 통째로)","L_awake_memory_20",2560),("사람이 고른 표 법칙 46개","k_tab__20",None),("빈 머리 + 문제마다 3배 시간","none__60",0),("빈 머리, 한 번 더","none_again",0)]
R={k:{r["id"]:r for r in json.load(open(f"sealed_{k}.json"))["R"]} for _,k,_ in L if os.path.exists(f"sealed_{k}.json")}; b=R["none__20"]; ok=lambda r:r["off"]<.03
def sign(g,l): n=g+l; return min(1,2*sum(math.comb(n,i) for i in range(max(g,l),n+1))/2**n) if n else 1
for nm,k,c in L:
    if k not in R: continue
    a=R[k]; g=sum(ok(a[i]) and not ok(b[i]) for i in b); l=sum(ok(b[i]) and not ok(a[i]) for i in b); la=[z<.03 for i in b for z in a[i].get("offs",[9]*0)]; both=[i for i in b if ok(a[i]) and ok(b[i])]
    print(f"| {nm} | {sum(map(ok,a.values()))} | {g} / {l} | {sum(la)} | {sum(r['law'] and ok(r) for r in a.values())} / {sum(r['law'] and not ok(r) for r in a.values())} | {sum(r['cpu'] for r in a.values()):.0f} | {c if c is not None else '–'} |",f"p={sign(g,l):.3f} both {len(both)} cpu {sum(b[i]['cpu'] for i in both):.0f}->{sum(a[i]['cpu'] for i in both):.0f} asked {sum(b[i]['asked'] for i in both)}->{sum(a[i]['asked'] for i in both)} gross sure wrong {sum(r['law'] and r['off']>=.1 for r in a.values())} broke {sum('broke' in r for r in a.values())}")
a,n=R["L_sleep__20"],R["L_sleep_nonet_20"]; print("net vs nonet",sum(ok(a[i]) and not ok(n[i]) for i in a),sum(ok(n[i]) and not ok(a[i]) for i in a))
a,n=R["L_sleep__20"],R["k_tab__20"]; print("own vs human",sum(ok(a[i]) and not ok(n[i]) for i in a),sum(ok(n[i]) and not ok(a[i]) for i in a))
a,n=R["L_sleep__20"],R["L_awake__20"]; print("sleep vs awake",sum(ok(a[i]) and not ok(n[i]) for i in a),sum(ok(n[i]) and not ok(a[i]) for i in a))
