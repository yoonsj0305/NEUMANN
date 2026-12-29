#!/bin/bash
cd "$(dirname "$0")"; ./run.sh des python3 -W ignore hanoi.py 60 1 > run/log_hanoi_1_1.txt 2>&1
for s in 13 14 15; do ./run.sh off python3 -W ignore official.py 90 $s > run/log_official_$s.txt 2>&1; done
for s in 2 3; do ./run.sh net python3 -W ignore netlearn.py 60 $s > run/log_netlearn_$s.txt 2>&1; PIPES=$s ./run.sh des python3 -W ignore hanoi.py 60 $s > run/log_hanoi_${s}_$s.txt 2>&1; ./run.sh pow python3 -W ignore power.py case33bw $s > run/log_power33_$s.txt 2>&1; ./run.sh pow python3 -W ignore power.py mv_oberrhein $s > run/log_powerob_$s.txt 2>&1; done
./run.sh beh python3 -W ignore behavetest.py 25 1 > run/log_behave_1.txt 2>&1; ./run.sh beh python3 -W ignore behavetest.py 25 2 > run/log_behave_2.txt 2>&1; ./run.sh pow python3 -W ignore power.py case33bw 1 > run/log_power33_1.txt 2>&1; ./run.sh pow python3 -W ignore power.py mv_oberrhein 1 > run/log_powerob_1.txt 2>&1; ./run.sh net python3 -W ignore netlearn.py 60 1 > run/log_whatif_1.txt 2>&1; touch run/q2_done
