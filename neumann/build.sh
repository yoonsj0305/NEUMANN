#!/bin/bash
cd "$(dirname "$0")"; g++ -O3 -march=native -ffast-math -std=c++17 -w -shared -fPIC exact.cpp -o exact.new && mv exact.new exact.so
