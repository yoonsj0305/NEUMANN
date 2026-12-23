"""evaluator side: ten new layered worlds from the generator of FAILEV (fe_world.layered, unchanged), seeds never used before. python3 worlds.py <i> <dir>"""
import sys,os,json
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../results/L3/failev')); import fe_world as W
i,d=sys.argv[1:3]; H,lv,P,V,T=W.layered(f'NEURAL-T|{i}'); json.dump({'learn':P,'more':[],'eval':V},open(f'{d}/fit/T{i}_fit.json','w')); json.dump({'hidden':H,'layer':lv,'problems':T},open(f'{d}/truth/T{i}_truth.json','w')); print(i,flush=True)
