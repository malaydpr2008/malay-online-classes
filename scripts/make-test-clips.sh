#!/usr/bin/env bash
# Generate the video test clips (slice 004 research R16) with ffmpeg's built-in sources.
# Usage: scripts/make-test-clips.sh [out-dir] [seconds]   (default: .test-clips, 6 s)
# Clips are never committed; pytest generates its own copies (apps/api/videos/tests/conftest.py).
set -euo pipefail
out="${1:-.test-clips}"
secs="${2:-6}"
mkdir -p "$out"
enc=(-c:v libx264 -preset ultrafast -pix_fmt yuv420p)
clip() { # name size [audio-frequency]
  local name="$1" size="$2" freq="${3:-}"
  local audio=()
  [[ -n "$freq" ]] && audio=(-f lavfi -i "sine=frequency=$freq:duration=$secs" -c:a aac -shortest)
  ffmpeg -v error -y -f lavfi -i "testsrc2=size=$size:rate=25:duration=$secs" "${audio[@]}" "${enc[@]}" "$out/$name.mp4"
}
clip 1080p 1920x1080 440
clip 720p 1280x720 330
clip vertical 720x1280 220
clip silent 640x360
head -c 2048 "$out/720p.mp4" > "$out/corrupt.mp4"
echo "clips in $out: $(ls "$out" | tr '\n' ' ')"
