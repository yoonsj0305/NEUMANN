"""learn a sense for what lies beyond from the sixteen measured tables prototype 4 was built with -> store   python3 test/practise.py <store.json>"""
import sys,os,time,warnings; warnings.filterwarnings("ignore"); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+"/.."); from several import *; sys.path.append(os.path.dirname(os.path.abspath(__file__))+"/../../prototype4"); import data; from compare import edge
st=Store(sys.argv[1]); t=time.process_time()
for nm in data.T:
    d=data.T[nm](); X,y,c,G=d["X"][:,0],d["y"],d["c"],d["G"]; practise(X,y,c,G,st); a=~edge(d["X"],c,G); practise(X[a],y[a],c[a],G,st)
st.facts["beyond"]["cost"]=round(time.process_time()-t,1); st.save(); print("practised on",len(data.T),"tables,",st.facts["beyond"]["n"],"explanations,",st.facts["beyond"]["cost"],"CPU s; weights",np.round(sense(st),2).tolist())
