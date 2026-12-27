#!/bin/bash
cd "$(dirname "$0")"; gcc -O3 -march=native -ffast-math -w -shared -fPIC selfp.c -o selfp.so
