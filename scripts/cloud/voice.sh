#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 2 || ! $1 =~ ^[a-z0-9_]+$ ]]; then
    printf 'Usage: bash scripts/cloud/voice.sh CLIP TARGET_SECONDS\n' >&2
    exit 2
fi

repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
runtime=${TOWN_RUNTIME_DIR:-"$(dirname -- "$repo")/.town-story-runtime"}
cd -- "$repo"
clip="bounce/clips/$1"
if [[ ! -s "$clip/script.txt" ]]; then
    printf 'Missing script at %s/script.txt\n' "$clip" >&2
    exit 1
fi
mkdir -p "$clip/audio"
# The engine reuses a user recording or an existing synthesized voice.
if ! compgen -G "$clip/audio/vo_raw.*" >/dev/null; then
    raw=$(mktemp "$clip/audio/.flite-XXXXXX.wav")
    trap 'rm -f -- "$raw"' EXIT
    ffmpeg -nostdin -v error -y -f lavfi -i "flite=textfile=$clip/script.txt:voice=slt" \
        -c:a pcm_s16le "$raw"
    mv -- "$raw" "$clip/audio/vo_raw.wav"
fi
"$runtime/venv/bin/python" make_video.py voice "$1" --target "$2"
