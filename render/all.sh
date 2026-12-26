#!/bin/bash
# every picture at full size, then the small copies for the README. all.sh [out dir] [samples] [width]
cd "$(dirname "$0")/.." && O=${1:-render} N=${2:-160} W=${3:-2560}
for v in ${VIEWS:-hero output frontend cell hbt}; do nice "$HOME/eda/blender/bin/python" render/scene.py layout/out/npo_driver.gds "$O/$v.png" $v "$N" "$W" 2>&1 | grep -E "^rendered|Error"; done
[ "$O" = render ] && for f in render/*.png; do n=${f##*/}; sips -s format jpeg -s formatOptions 85 -Z 1600 "$f" --out "docs/renders/${n%.png}.jpg" >/dev/null || exit 1; done
true
