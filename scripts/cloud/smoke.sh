#!/usr/bin/env bash
set -euo pipefail

repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
runtime=${TOWN_RUNTIME_DIR:-"$(dirname -- "$repo")/.town-story-runtime"}
python="$runtime/venv/bin/python"
cd -- "$repo"
name="cloud_smoke_$(date +%s)_$$"
clip="bounce/clips/$name"

mkdir -- "$clip"
"$python" make_video.py new "$name" --script examples/cloud-smoke/script.txt
cp -- examples/cloud-smoke/plan.json "$clip/plan.json"
bash scripts/cloud/voice.sh "$name" 3
"$python" make_video.py check "$name" | tee "$clip/check.log"
grep -Fxq '0 problem(s)' "$clip/check.log"
bash scripts/cloud/render.sh "$name" --res 180x320 --samples 2
"$python" bounce/tools/frame_qc.py "$clip"
ffmpeg -nostdin -v error -xerror -i "$clip/out.mp4" -f null -
"$python" - "$clip" <<'PY'
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops

clip = Path(sys.argv[1])
video = clip / "out.mp4"
probe = json.loads(subprocess.check_output(
    ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)]
))
picture = next(s for s in probe["streams"] if s["codec_type"] == "video")
sound = next(s for s in probe["streams"] if s["codec_type"] == "audio")
timings = json.loads((clip / "timings.json").read_text())
frames = sorted((clip / "segs" / "0" / "frames").glob("*.png"))
assert (picture["codec_name"], picture["width"], picture["height"], picture["r_frame_rate"]) == (
    "h264", 180, 320, "24/1"
), picture
assert sound["codec_name"] == "aac", sound
assert 1 < float(probe["format"]["duration"]) < 4, probe["format"]
assert 1 < len(frames) == round(24 * timings["duration"]) == int(picture["nb_frames"])
assert len(timings["words"]) == len(timings["times"]) == 5
with Image.open(frames[0]) as first, Image.open(frames[len(frames) // 2]) as middle:
    assert ImageChops.difference(first.convert("RGB"), middle.convert("RGB")).getbbox(), "Frames are identical"
print(f"Verified {len(frames)} frames, H.264 video and AAC audio -> {video.resolve()}")
PY
