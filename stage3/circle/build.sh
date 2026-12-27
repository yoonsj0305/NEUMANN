#!/bin/bash
cd "$(dirname "$0")/eng"; for f in form mach follow; do gcc -O3 -w -march=native -shared -fPIC $f.c -o $f.so; done
