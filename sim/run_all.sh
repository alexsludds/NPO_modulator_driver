#!/bin/bash
# every transistor-level sweep behind the README tables and figures. Finished corner cases are kept in results/cache_*.jsonl, so it can be restarted.
# NG_SLOTS (default 8, see ng.py) limits the number of simultaneous simulations over all sweeps.
cd "$(dirname "$0")/.." || exit 1; export VECLIB_MAXIMUM_THREADS=1 NW=${NW:-5}
( python3 sim/eyes.py pam106 && python3 sim/eyes.py nrz53 nrz106 pam53 ) > results/eyes.log 2>&1 &
for m in pvt boost swing loss; do python3 sim/corners.py $m > results/$m.log 2>&1; done &
python3 sim/sens.py > results/sens.log 2>&1 &
wait
