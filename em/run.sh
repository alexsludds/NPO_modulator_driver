#!/bin/bash
# full-wave extraction: run.sh name nports [first]   (needs Docker with the ihp-ems image; one port at a time, NT threads)
D=$(cd "$(dirname "$0")" && pwd); mkdir -p "$D/out"
for p in $(seq "${3:-1}" "$2"); do docker run --rm -m 3g -v "$D":/em -w /em -e NT="${NT:-6}" -e MF="${MF:-1}" -e TAG="${TAG:-}" ihp-ems nice python3 fdtd.py "$1" "$p" > "$D/out/$1${TAG:-}_$p.log" 2>&1; grep -E "^cells|rror|^Time" "$D/out/$1${TAG:-}_$p.log" | tr '\n' ' '; echo "$1 $p"; done
