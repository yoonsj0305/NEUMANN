"""FAILEV: writes the problems and, apart from them, the answers. The only program besides judge.py that knows an answer.
layered() is taken as text from results/L3/causes/code/more320.py, so the worlds are the used ones.   python3 prepare.py <problem dir> <answer dir> [dry]"""
import sys,os,json,random
HERE=os.path.dirname(os.path.abspath(__file__)); S3=os.path.abspath(os.path.join(HERE,'../../../..')); sys.path.insert(0,S3)
import abs_lang as L
src=open(os.path.join(S3,'results/L3/causes/code/more320.py')).read(); exec(src[src.index('def layered('):src.index('_s=[]')])
if __name__=='__main__':
    A,B=sys.argv[1:3]; os.makedirs(A,exist_ok=True); os.makedirs(B,exist_ok=True)
    W=[('D1','FAILEV-DRY|1',20,12),('D2','FAILEV-DRY|2',20,12),('D3','FAILEV-DRY|3',60,12)] if sys.argv[3:]==['dry'] else [(f'H{g}',f'ABSVAL-DEV|H{g}',80,120) for g in (1,2,3,4,5)]+[(f'L{g}',f'ABSVAL-DEV-320|H{g}',320,120) for g in (1,2,4,5,6)]
    for n,seed,a,b in W:
        H,P,V,T=layered(seed,'H',a,b); json.dump({'world':n,'learn':P,'eval':V},open(f'{A}/{n}.json','w')); json.dump({i:t['judged'] for i,t in T.items()},open(f'{B}/{n}.json','w')); print(n,len(P),len(V))
