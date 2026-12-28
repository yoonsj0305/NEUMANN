#!/bin/bash
# go.sh <jobs file> <done flag>: two at a time, each writing its own log
cd "$(dirname "$0")"; xargs -a "$1" -P 2 -I@ sh -c './run.sh cmp python3 -W ignore @ > "run/log_$(echo @ | tr " ./" "___").txt" 2>&1'; touch "run/$2"
