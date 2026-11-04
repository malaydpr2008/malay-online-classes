#!/usr/bin/env bash
# SC-001 check (slice 004, quickstart § 2): upload a large file through tusd in 50 MB chunks, cut the
# connection in the middle of a chunk at ~40 %, wait, and resume from the server's offset. Prints the
# bytes the client had to send again (0 means nothing was re-sent) and the upload time.
#
# Usage: scripts/tus-resume-check.sh <file> <ticket> [base-url] [pause-seconds]
#   ticket: `just shell` → from videos import tickets; tickets.issue(user_id=<staff id>, max_bytes=<size>)
set -euo pipefail
file="${1:?file}"; ticket="${2:?ticket}"; base="${3:-http://127.0.0.1:8080}"; pause="${4:-60}"
chunk=$((50 * 1024 * 1024))
size=$(stat -c%s "$file")
b64() { printf %s "$1" | base64 -w0; }
# exactly one chunk (tail|head would die of SIGPIPE under pipefail)
read_chunk() { dd if="$file" iflag=skip_bytes,count_bytes skip="$1" count="$2" bs=4M status=none; }
hdr() { tr -d '\r' | awk -F': ' -v k="$1" 'tolower($1)==k {print $2}'; }

location=$(curl -s -i -X POST "$base/uploads/" -H "Tus-Resumable: 1.0.0" -H "Upload-Length: $size" \
  -H "Upload-Metadata: filename $(b64 "$(basename "$file")"),filetype $(b64 video/mp4),ticket $(b64 "$ticket")" | hdr location)
[ -n "$location" ] || { echo "upload was refused (ticket?)" >&2; exit 1; }
echo "upload: $location ($size bytes)"

start=$(date +%s); offset=0; cut_done=0; sent_total=0
while [ "$offset" -lt "$size" ]; do
  length=$(( size - offset < chunk ? size - offset : chunk ))
  if [ "$cut_done" = 0 ] && [ "$offset" -ge $(( size * 2 / 5 )) ]; then
    # the "network drop": send ~half a chunk, then kill the connection
    read_chunk "$offset" "$length" | timeout 3 curl -s -o /dev/null --limit-rate 8M \
      -X PATCH "$location" -H "Tus-Resumable: 1.0.0" -H "Upload-Offset: $offset" \
      -H "Content-Type: application/offset+octet-stream" --data-binary @- || true
    sent_total=$(( sent_total + length / 2 ))
    echo "connection cut at offset $offset; waiting ${pause}s"
    sleep "$pause"
    cut_done=1
    before=$offset
    offset=$(curl -s -I "$location" -H "Tus-Resumable: 1.0.0" | hdr upload-offset)
    echo "server kept $(( offset - before )) bytes of the cut chunk; resuming at $offset"
    continue
  fi
  read_chunk "$offset" "$length" | curl -s -o /dev/null -X PATCH "$location" \
    -H "Tus-Resumable: 1.0.0" -H "Upload-Offset: $offset" -H "Content-Type: application/offset+octet-stream" \
    --data-binary @-
  sent_total=$(( sent_total + length ))
  offset=$(curl -s -I "$location" -H "Tus-Resumable: 1.0.0" | hdr upload-offset)
done
elapsed=$(( $(date +%s) - start - pause ))
echo "done: $size bytes in ${elapsed}s of transfer; client sent $sent_total bytes; re-sent $(( sent_total - size )) bytes"
