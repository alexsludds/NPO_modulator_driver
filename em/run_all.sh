#!/bin/bash
# every full-wave run behind em/extracted.json: 2 at a time, about 3 GB each. Then: python3 em/lcm.py plot
cd "$(dirname "$0")" || exit 1; mkdir -p out
( for p in 1 2 3 4; do echo fi $p; echo fo $p; done; for p in 1 2 3 4 5 6; do echo cell $p; done; for p in $(seq 1 13); do echo fe $p; done
  for l in la110 la220 lb110 lb220; do echo $l 1; echo $l 3; done ) | NT=${NT:-4} xargs -P "${NP:-2}" -L 1 bash -c './run.sh $0 $1 $1'
