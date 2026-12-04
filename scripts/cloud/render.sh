#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 || ! $1 =~ ^[a-z0-9_]+$ ]]; then
    printf 'Usage: bash scripts/cloud/render.sh CLIP [STORY_RENDER_OPTIONS]\n' >&2
    exit 2
fi

repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
runtime=${TOWN_RUNTIME_DIR:-"$(dirname -- "$repo")/.town-story-runtime"}
cd -- "$repo"
export BLENDER="$runtime/blender-headless"
clip="bounce/clips/$1"
shift
"$runtime/venv/bin/python" bounce/tools/story_render.py "$clip" --jobs 1 "$@"

# The upstream -shortest mux can drop reordered H.264 frames at the audio end.
# Reuse the complete encoded picture and the finished mix for browser export.
export_file=$(mktemp "$clip/.export-XXXXXX.mp4")
trap 'rm -f -- "$export_file"' EXIT
ffmpeg -nostdin -v error -y -i "$clip/silent.mp4" -i "$clip/audio/final_audio.wav" \
    -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -movflags +faststart "$export_file"
mv -- "$export_file" "$clip/out.mp4"
