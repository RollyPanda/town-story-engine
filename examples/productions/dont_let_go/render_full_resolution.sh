#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
runtime=${TOWN_RUNTIME_DIR:-/workspace/.town-story-runtime}
export TOWN_PREVIEW_DIR=final_1080
export TOWN_RENDER_RESOLUTION=1080x1920
export LP_NUM_THREADS=3 OMP_NUM_THREADS=3
mkdir -p -- "$TOWN_PREVIEW_DIR"
exec 9>"$TOWN_PREVIEW_DIR/render.lock"
flock -n 9
printf 'Rendering 1080×1920 at 24 fps from the approved expression revision.\n'
for item in timeline.json audio.wav; do
    if [[ -e "$TOWN_PREVIEW_DIR/$item" ]]; then
        cmp -s -- "expression_revision/$item" "$TOWN_PREVIEW_DIR/$item"
    else
        cp -- "expression_revision/$item" "$TOWN_PREVIEW_DIR/$item"
    fi
done
mapfile -t timeline < <(jq -r '.[].name' "$TOWN_PREVIEW_DIR/timeline.json")
for shot in "${timeline[@]}"; do
    printf 'Rendering %s at %s\n' "$shot" "$(date -u +%FT%TZ)"
    if ! "$runtime/blender-headless" -b --python episode_scene.py -- "$shot"; then
        printf 'Retrying %s from the first missing or incomplete frame\n' "$shot"
        "$runtime/blender-headless" -b --python episode_scene.py -- "$shot"
    fi
done
"$runtime/venv/bin/python" episode.py mux
deliver=/workspace/shared/downloads/Dont_Let_Go_1080x1920.mp4
cp -- "$TOWN_PREVIEW_DIR/Dont_Let_Go_Full_Preview.mp4" "${deliver}.partial"
mv -- "${deliver}.partial" "$deliver"
printf 'Verified and exported at %s → %s\n' "$(date -u +%FT%TZ)" "$deliver"
