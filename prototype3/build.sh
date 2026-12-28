#!/bin/bash
cd "$(dirname "$0")"; g++ -O3 -march=native -std=c++17 -shared -fPIC many.cpp -o many.so && [ ! -e systems.cpp ] || g++ -O3 -march=native -std=c++17 -shared -fPIC systems.cpp -o systems.so && g++ -O3 -march=native -std=c++17 -shared -fPIC designs.cpp -o designs.so; [ -e ../prototype2/exact.so ] || ../prototype2/build.sh
