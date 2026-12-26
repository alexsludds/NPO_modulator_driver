#!/bin/bash
# DRC (parallel table groups) and LVS in the ihp-eda container. usage: verify.sh gds [drc|lvs|all]
set -u; D=$(cd "$(dirname "$0")" && pwd); G=$1; W=${2:-all}; PDK=${PDK_ROOT_IHP:-$HOME/eda/IHP-Open-PDK}
B=/w; KT=/pdk/ihp-sg13g2/libs.tech/klayout/tech
# NATIVE=1: local KLayout.app and ~/eda/venv instead of Docker
if [ -n "${NATIVE:-}" ]; then B="$D/out"; KT="$PDK/ihp-sg13g2/libs.tech/klayout/tech"; export PATH="/Applications/KLayout/klayout.app/Contents/MacOS:$HOME/eda/venv/bin:$PATH" PDK_ROOT="$PDK" PDK=ihp-sg13g2 KLAYOUT_PATH="$PDK/ihp-sg13g2/libs.tech/klayout"; fi
run() { if [ -n "${NATIVE:-}" ]; then (cd "$D/out" && "$@"); return; fi; docker run --rm -v "$PDK":/pdk:ro -v "$D/out":/w -w /w -e PDK_ROOT=/pdk -e PDK=ihp-sg13g2 -e QT_QPA_PLATFORM=offscreen --platform linux/amd64 ihp-kl "$@"; }
if [ "$W" != lvs ]; then run python3 $KT/drc/run_drc.py --path=$B/$G --topcell=npo_driver --run_dir=$B/drc${RUN:-} --run_mode=flat --mp=${DRCMP:-4} ${DRCOPT:-} > "$D/out/drc.log" 2>&1 & fi
if [ "$W" != drc ]; then run python3 $KT/lvs/run_lvs.py --layout=$B/$G --netlist=$B/npo_driver.cdl --topcell=npo_driver --run_dir=$B/lvs${RUN:-} > "$D/out/lvs.log" 2>&1 & fi
wait
