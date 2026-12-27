#!/bin/bash
g++ -O3 -march=native -ffast-math -std=c++17 -w -shared -fPIC cas.cpp -o cas.so 2>&1 | grep -E "error" | head
