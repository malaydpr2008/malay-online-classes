#!/usr/bin/env sh
# Download the search embedding model (slice 010, research R4): multilingual-e5-small, int8 ONNX export,
# from a pinned Hugging Face revision, each file checked against its SHA-256. Idempotent: files whose hash
# already matches are kept. Usage: search-model.sh [target-dir]   (default: .cache/models/e5-small)
# Used by `just search-model` (from the repo root), the API Dockerfile's model stage and CI. POSIX sh (python:slim).
set -eu

REPO="Xenova/multilingual-e5-small"
REVISION="761b726dd34fb83930e26aab4e9ac3899aa1fa78"
TARGET="${1:-.cache/models/e5-small}"

# published path | local name | sha256
FILES="onnx/model_quantized.onnx|model_quantized.onnx|f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193
tokenizer.json|tokenizer.json|0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39"

sha() { sha256sum "$1" | cut -d' ' -f1; }

fetch() {
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL --retry 3 -o "$2" "$1"
  else
    python3 -c "import sys, urllib.request; urllib.request.urlretrieve(sys.argv[1], sys.argv[2])" "$1" "$2"
  fi
}

mkdir -p "$TARGET"
echo "$FILES" | while IFS='|' read -r remote name expected; do
  dest="$TARGET/$name"
  if [ -f "$dest" ] && [ "$(sha "$dest")" = "$expected" ]; then
    echo "ok      $name"
    continue
  fi
  echo "fetch   $name"
  fetch "https://huggingface.co/$REPO/resolve/$REVISION/$remote" "$dest.part"
  actual="$(sha "$dest.part")"
  if [ "$actual" != "$expected" ]; then
    rm -f "$dest.part"
    echo "FAIL    $name: sha256 $actual, expected $expected" >&2
    exit 1
  fi
  mv "$dest.part" "$dest"
  echo "ok      $name"
done
echo "$REPO@$REVISION" > "$TARGET/REVISION"
