#!/bin/bash
# the second sample of the unseen tables for prototype 3 and Operon
cd "$(dirname "$0")"; while pgrep -x xargs >/dev/null; do sleep 3; done; export NEW=1; xargs -a j4.txt -P 2 -I@ sh -c './run.sh new python3 -W ignore @ > "run/log_new_$(echo @ | tr " ./" "___").txt" 2>&1'; cp /tmp/p3new/run/cmp_p3_* run/; touch run/new2_done
