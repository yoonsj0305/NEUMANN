#!/bin/bash
cd "$(dirname "$0")"; gcc -O3 -march=native -ffast-math -w -shared -fPIC rel.c -o rel.so
