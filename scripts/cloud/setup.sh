#!/usr/bin/env bash
set -euo pipefail

repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
repo_parent=$(dirname -- "$repo")
runtime=${TOWN_RUNTIME_DIR:-"$repo_parent/.town-story-runtime"}
runtime=$(mkdir -p -- "$runtime" && cd -- "$runtime" && pwd)
export UV_CACHE_DIR="${UV_CACHE_DIR:-$runtime/uv-cache}"
export UV_PYTHON_INSTALL_DIR="${UV_PYTHON_INSTALL_DIR:-$runtime/pythons}"
export UV_LINK_MODE=copy

for tool in uv ffmpeg ffprobe; do
    if ! command -v "$tool" >/dev/null; then
        printf 'Missing cloud prerequisite: %s\n' "$tool" >&2
        exit 1
    fi
done

# Blender 5.1 and the patched PocketSphinx release provide Python 3.13 wheels.
if [[ ! -x "$runtime/venv/bin/python" ]]; then
    uv venv --python 3.13 "$runtime/venv"
fi
uv pip sync --only-binary :all: --python "$runtime/venv/bin/python" \
    "$repo/scripts/cloud/requirements.lock.txt"
uv pip check --python "$runtime/venv/bin/python"

mkdir -p "$runtime/cache" "$runtime/config"
cat > "$runtime/blender-headless" <<'LAUNCHER'
#!/usr/bin/env bash
set -euo pipefail
runtime=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
export XDG_CACHE_HOME="$runtime/cache"
export XDG_CONFIG_HOME="$runtime/config"
export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe EGL_PLATFORM=surfaceless
export LP_NUM_THREADS="${LP_NUM_THREADS:-4}" OMP_NUM_THREADS="${OMP_NUM_THREADS:-4}"
unset DISPLAY WAYLAND_DISPLAY
if [[ ${1:-} == --version && $# == 1 ]]; then
    exec "$runtime/venv/bin/python" -c 'import bpy; print("Blender", bpy.app.version_string)'
fi
if [[ ${1:-} != -b || ${2:-} != --python || $# -lt 3 ]]; then
    printf 'Usage: blender-headless -b --python script.py [-- script arguments]\n' >&2
    exit 2
fi
shift 2
exec "$runtime/venv/bin/python" -u -c '
import runpy
import sys

sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
' "$@"
LAUNCHER
chmod +x "$runtime/blender-headless"

"$runtime/blender-headless" --version
"$runtime/venv/bin/python" -c 'import cv2, edge_tts, numpy, PIL, pocketsphinx, scipy, soundfile'
ffmpeg -nostdin -v error -f lavfi -i flite=text=Ready -f null -
printf 'Town Story runtime ready at %s\n' "$runtime"
