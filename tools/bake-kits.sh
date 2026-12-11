#!/bin/bash
# Star kits (docs/design.md "Star kits"): bake every kit of a troop (data/kits.json) on each of its models (the Common and
# the four grades), then pack each as assets/units/<model>/kit-<kit>.webp/.json at the grade sheet's px per metre, with the
# nameplate at the body's head.     tools/bake-kits.sh soldier [kit ...]      JOBS=3 by default (Blender runs at once)
set -e; cd "$(dirname "$0")/.."; t=$1; shift
kits=${*:-$(python3 -c "import json;print(' '.join(json.load(open('data/kits.json'))['$t']))")}
log=$(mktemp -d); echo "logs: $log"
for m in $t $t-g1 $t-g2 $t-g3 $t-g4; do for k in $kits; do echo "$m $k"; done; done | xargs -P ${JOBS:-3} -L 1 sh -c '
 m=$0; k=$1; bake=tools/bake-unit.py; [ "$(python3 -c "import json;print(json.load(open(\"data/bake.json\")).get(\"$m\",{}).get(\"hover\") and 1 or \"\")")" ] && bake=tools/bake-hover.py
 KIT=$k timeout 900 blender -b --python $bake -- $m --look field --out frames-k-$k > '$log'/$m-$k.bake 2>&1 || { echo "$m $k: bake failed, see '$log'/$m-$k.bake"; exit 0; }
 python3 tools/pack-unit.py $m --look field --frames frames-k-$k --name kit-$k --ppm-of $m/sheet-v2.json --head-of $m/sheet-v2.json | tail -1'
