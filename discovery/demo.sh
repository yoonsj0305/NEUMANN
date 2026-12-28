#!/bin/bash
# the whole prototype on one table: build, fetch the authors' four problems, run. about five minutes
cd "$(dirname "$0")"; g++ -O3 -march=native -ffast-math -std=c++17 -w -shared -fPIC exact.cpp -o exact.so || exit 1
python3 -c "import jax,optax" 2>/dev/null || pip install -q jax optax
D=${LLMSR_REPO:-../../deep-symbolic-mathematics/llm-sr}; [ -d "$D" ] || git clone -q --depth 1 https://github.com/deep-symbolic-mathematics/LLM-SR "$D"
export LLMSR="$D/data"; python3 -W ignore official.py ${1:-bactgrow} ${2:-300} ${3:-11} 1
