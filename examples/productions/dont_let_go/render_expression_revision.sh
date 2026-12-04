#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
runtime=${TOWN_RUNTIME_DIR:-/workspace/.town-story-runtime}
export TOWN_PREVIEW_DIR=expression_revision
export LP_NUM_THREADS=3 OMP_NUM_THREADS=3
mkdir -p -- "$TOWN_PREVIEW_DIR"
exec 9>"$TOWN_PREVIEW_DIR/render.lock"
flock -n 9
"$runtime/venv/bin/python" episode.py prepare
for shot in dinner chase; do
    if [[ ! -e "$TOWN_PREVIEW_DIR/$shot" ]]; then
        cp -al -- "clouds_revision/$shot" "$TOWN_PREVIEW_DIR/$shot"
    fi
done
mapfile -t timeline < <(jq -r '.[].name' "$TOWN_PREVIEW_DIR/timeline.json")
for shot in chair arrival "${timeline[@]}"; do
    expected=$(jq -r --arg shot "$shot" '.[] | select(.name==$shot) | .frames' "$TOWN_PREVIEW_DIR/timeline.json")
    printf -v last '%04d' "$expected"
    [[ ! -s "$TOWN_PREVIEW_DIR/$shot/$last.png" ]] || continue
    printf 'Rendering %s\n' "$shot"
    "$runtime/blender-headless" -b --python episode_scene.py -- "$shot"
done
"$runtime/venv/bin/python" episode.py mux
cp -- "$TOWN_PREVIEW_DIR/Dont_Let_Go_Full_Preview.mp4" /workspace/shared/downloads/Dont_Let_Go_Expression_Revision.mp4
printf 'Expression revision verified at %s\n' "$(date -u +%FT%TZ)"
