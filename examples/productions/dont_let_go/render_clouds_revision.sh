#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
runtime=${TOWN_RUNTIME_DIR:-/workspace/.town-story-runtime}
export TOWN_PREVIEW_DIR=clouds_revision
export LP_NUM_THREADS=3 OMP_NUM_THREADS=3
mkdir -p -- "$TOWN_PREVIEW_DIR"
exec 9>"$TOWN_PREVIEW_DIR/render.lock"
flock -n 9
printf 'Starting revision at %s\n' "$(date -u +%FT%TZ)"
"$runtime/venv/bin/python" episode.py prepare
# The indoor dinner is independent of the trail and orchard scenery.
if [[ ! -e "$TOWN_PREVIEW_DIR/dinner" ]]; then
    cp -al -- full_preview/dinner "$TOWN_PREVIEW_DIR/dinner"
fi
mapfile -t timeline < <(jq -r '.[].name' "$TOWN_PREVIEW_DIR/timeline.json")
for shot in catch orchard "${timeline[@]}"; do
    case "$shot" in
      dinner) continue ;;
      catch|orchard)
        expected=$(jq -r --arg shot "$shot" '.[] | select(.name==$shot) | .frames' "$TOWN_PREVIEW_DIR/timeline.json")
        printf -v last '%04d' "$expected"
        [[ ! -s "$TOWN_PREVIEW_DIR/$shot/$last.png" ]] || continue ;;
    esac
    printf 'Rendering %s\n' "$shot"
    "$runtime/blender-headless" -b --python episode_scene.py -- "$shot"
done
"$runtime/venv/bin/python" episode.py mux
cp -- "$TOWN_PREVIEW_DIR/Dont_Let_Go_Full_Preview.mp4" /workspace/shared/downloads/Dont_Let_Go_Revised_Full_Preview.mp4
printf 'Revision verified at %s\n' "$(date -u +%FT%TZ)"
