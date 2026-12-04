#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
runtime=${TOWN_RUNTIME_DIR:-"$(cd -- ../../.. && pwd)/../.town-story-runtime"}
export TOWN_STORY_FPS=24
py="$runtime/venv/bin/python"
if [[ ! -f audio/vo.wav ]]; then
  printf 'Add the aligned narration take at audio/vo.wav before rendering.\n' >&2
  exit 1
fi
for group in "0 1 2 3" "4 5 6 7" "8 9 10 11" "12 13 14 15" "16"; do
  read -r -a shots <<< "$group"
  "$py" render_review.py "${shots[@]}"
done
"$py" render_review.py --post
