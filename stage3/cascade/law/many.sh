#!/bin/bash
# ten draws of the numbers, three noise levels, with and without growth
cd "$(dirname "$0")"; for n in 0.002 0.005 0.02; do for s in 11 12 13 14 15 16 17 18 19 20; do for g in 1 0; do echo "== noise $n seed $s grow $g"; ./law $s $g $n; done; done; done
