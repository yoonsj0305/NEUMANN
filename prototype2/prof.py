from core import *
import cProfile
o,N,y=official("bactgrow"); X,Y=o["train"]; sx=np.sqrt(np.mean(X**2,0)); sy=Y.std()
for n in(48,100,200,400,1000):
    t=time.process_time(); F,k=search(X[:n]/sx,Y[:n]/sy,X[1000:1500]/sx,Y[1000:1500]/sy,"sq cube sqrt exp log sin cos tanh abs inv".split(),6.,seed=1); print("rows",n,"expressions per second",round(k/6))
