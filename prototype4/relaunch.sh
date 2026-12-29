#!/bin/bash
# once the present queue is over, run it again: what is done is skipped
cd "$(dirname "$0")"; while pgrep -x xargs >/dev/null; do sleep 3; done; ./go.sh j2.txt k_done
