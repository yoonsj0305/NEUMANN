import sys; sys.path.insert(0,"/home/claude/neumann/stage3/joint/tried"); from s3 import *; from eye import Plain; import pickle
keep={}
for rec in sys.argv[3:]: r,(A,B,best,S,D)=study(rec,by_eye(Plain()),float(sys.argv[1])); show(r); keep[rec]=(r,best.C,[s[0].C for s in S],D)
pickle.dump(keep,open(sys.argv[2],"wb"))
