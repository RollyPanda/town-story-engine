#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
runtime=${TOWN_RUNTIME_DIR:-/workspace/.town-story-runtime}
export LP_NUM_THREADS=3 OMP_NUM_THREADS=3
exec 9>full_preview/render.lock
flock -n 9
printf 'Starting full preview at %s\n' "$(date -u +%FT%TZ)"
"$runtime/venv/bin/python" episode.py prepare
for shot in $(jq -r '.[].name' full_preview/timeline.json); do
    printf 'Rendering %s\n' "$shot"
    "$runtime/blender-headless" -b --python episode_scene.py -- "$shot"
done
"$runtime/venv/bin/python" episode.py mux
cp -- full_preview/Dont_Let_Go_Full_Preview.mp4 /workspace/shared/downloads/Dont_Let_Go_Full_Preview.mp4
printf 'Full preview verified at %s\n' "$(date -u +%FT%TZ)"
