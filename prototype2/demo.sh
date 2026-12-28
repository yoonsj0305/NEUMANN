#!/bin/bash
# build, then find the variables that matter in one law (about a minute)
cd "$(dirname "$0")"; ./build.sh || exit 1; python3 -c "import jax,optax,numpy" 2>/dev/null || pip install -q jax optax numpy
python3 - <<'P'
import numpy as np
r=np.random.default_rng(1); m,h,g,T=[r.uniform(a,b,2500) for a,b in((1,5),(1,5),(1,3),(2,6))]; np.savetxt("/tmp/neumann_demo.csv",np.c_[m,h,g,T,m*np.cos(2.2*h*g/T)/(1+(h*g/T)**1.6)+2*m],delimiter=",",header="mass,height,gravity,heat,answer",comments="")
P
python3 -W ignore neumann.py /tmp/neumann_demo.csv 60
