#!/bin/bash
./run.sh build g++ -O3 -march=native -ffast-math -std=c++17 -w -shared -fPIC un.cpp -o un.so 2>&1 | grep -E "error" | head
