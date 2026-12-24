#!/bin/sh
# Rebuild the Cayleon v10c TEST map from the live v10 map. PACK_DIR = folder with Katalaner's Beach Club v1.0.0 files
# (not in this repo: its licence forbids redistribution).
set -e
H=$(dirname "$0"); D=$H/../../maps/shadowlands-cayleon; PACK_DIR=${1:?usage: make_v10c.sh PACK_DIR}; T=$(mktemp -d)
python3 "$H/build_v10c.py" "$D/Cayleon_Shadowlands_v10.map" "$T/a.map" "$PACK_DIR/beach-club-1.0.0.prefab"
python3 "$H/move_club.py" "$T/a.map" "$T/b.map" "$PACK_DIR"
python3 "$H/cabin_roofs.py" "$T/b.map" "$D/Cayleon_Shadowlands_v10c_Test.map"
python3 - "$T" "$D" <<'PY'
import json,sys; t,d=sys.argv[1:3]
json.dump({'1_build_v10c':json.load(open(t+'/a.map.changes.json')),'2_move_club':json.load(open(t+'/b.map.changes.json')),'3_cabin_roofs':json.load(open(d+'/Cayleon_Shadowlands_v10c_Test.map.changes.json'))},open(d+'/v10c_changes.json','w'),indent=1)
PY
rm -f "$D/Cayleon_Shadowlands_v10c_Test.map.changes.json"; rm -rf "$T"
(cd "$D" && sha256sum Cayleon_Shadowlands_v10c_Test.map > Cayleon_Shadowlands_v10c_Test.map.sha256)
