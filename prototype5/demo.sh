#!/bin/bash
# about two minutes, no internet, no GPU. The true systems need the environment that NETPY points to.
cd "$(dirname "$0")"
echo "########## what one change does to a whole"; python3 -W ignore neumann.py law frame 3
echo; echo "########## a frame seen from outside: which law does its metal follow?"; python3 -W ignore neumann.py whole frame 4
echo; echo "########## the 33-node power network: nobody told it that lines can be exchanged"; python3 -W ignore neumann.py rebuild power33 5
