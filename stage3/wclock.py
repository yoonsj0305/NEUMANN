"""Deterministic work clock (2026-12-06, P0 of the AKD-1 review).

Budgets were CPU seconds: the same code on the same data took different paths under different load. Here the engine's
budgets run on counted work instead: the hot loops call tick(kind, n), and the clock is the weighted sum of the counts,
in "virtual seconds" (weights calibrated once against real CPU, kept as data in wclock_weights.json). Real CPU is still
measured, for reporting only.

on(): time.process_time is replaced by the work clock for every module (budget checks everywhere then use it), and the
CPU-timer slices become cooperative: tick() raises the slice exception at a counted point once the slice is spent."""
import json
import os
import time

REAL = time.process_time          # the real CPU clock, for reporting
ON = [False]
V = [0.0]                         # virtual seconds so far
COUNTS = {}                       # kind -> count (for calibration and reporting)
W = {"call_row": 2.0e-6, "decode": 1.5e-4, "struct_check": 6.0e-6, "fold_check": 2.0e-6, "body_examples": 4.0e-2,
     "plan_seq": 5.0e-2, "plan_node": 6.0e-6, "probe_row": 1.0e-5, "merge": 2.0e-5, "now": 1.0e-6}
DEAD = [None]                     # (virtual deadline, exception class) of the armed slice, or None


def load_weights(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "wclock_weights.json")):
    if os.path.exists(path):
        W.update(json.load(open(path)))


def tick(kind, n=1):
    COUNTS[kind] = COUNTS.get(kind, 0) + n
    if ON[0]:
        V[0] += W.get(kind, 1.0e-6) * n
        d = DEAD[0]
        if d is not None and V[0] > d[0]:
            DEAD[0] = None
            raise d[1]()


def now():
    """the virtual clock; every reading costs a little, so a loop that only watches the clock still ends"""
    if ON[0]:
        COUNTS["now"] = COUNTS.get("now", 0) + 1
        V[0] += W["now"]
        return V[0]
    return REAL()


def on():
    load_weights()
    ON[0] = True
    time.process_time = now


def arm(seconds, exc):
    DEAD[0] = (V[0] + seconds, exc)


def disarm():
    DEAD[0] = None
