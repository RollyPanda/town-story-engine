#!/usr/bin/env bash
# Assemble the four revised shots as a motion test after Blender renders them.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
shots=(roll wall orchard dinner)
lengths=(60 72 72 42)
paths=()
for index in "${!shots[@]}"; do
    shot=${shots[index]}
    count=${lengths[index]}
    printf -v end '%04d' "$count"
    test -s "production/$shot/$end.png"
    paths+=(-framerate 24 -start_number 1 -i "production/$shot/%04d.png")
done
# Stationary actors and cameras should produce identical frames once settled.
test "$(ffmpeg -v error -i production/wall/0066.png -f md5 -)" = \
     "$(ffmpeg -v error -i production/wall/0072.png -f md5 -)"
cmp -s production/dinner/0024.png production/dinner/0042.png
cmp -s production/orchard/0018.png production/orchard/0072.png
file=production/revised_motion_test.mp4
ffmpeg -nostdin -y -v error "${paths[@]}" \
    -filter_complex '[0:v][1:v][2:v][3:v]concat=n=4:v=1:a=0[v]' \
    -map '[v]' -c:v libx264 -preset fast -crf 18 -pix_fmt yuv420p -movflags +faststart "$file"
ffmpeg -nostdin -v error -xerror -i "$file" -f null -
actual=$(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 "$file")
test "$actual" = 246
cp -- "$file" /workspace/shared/downloads/Dont_Let_Go_Revised_Motion_Test.mp4
