#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
launcher=${TOWN_RUNTIME_DIR:-/workspace/.town-story-runtime}/blender-headless
for shot in wall dinner orchard roll; do
    LP_NUM_THREADS=3 "$launcher" -b --python production.py -- "$shot" --resume
done
bash export_tests.sh
