from stream import *; from operon import run
sec=float(sys.argv[1]); R=[]
for i in range(len(S)): X,Y=draw(i,3000,1); X2,Y2=draw(i,3000,50); P,tx,cp=run(X,Y,sec,1); a=nmse(P(X2),Y2); R.append(dict(problem=S[i][0],test=a,cpu=cp)); print("operon",S[i][0],"%.1e"%a,flush=True)
json.dump(R,open("run/stream_operon.json","w"))
