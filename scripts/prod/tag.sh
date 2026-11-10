#!/usr/bin/env bash
# Tag freshly built production images with the next free date tag (slice 014, data-model § Image tag):
# vYYYY.MM.DD (India date), then vYYYY.MM.DD-2, -3 … for later builds the same day. All three images get the
# same tag. Usage: scripts/prod/tag.sh <commit sha>   → prints the date tag.
set -eu
sha="${1:?usage: tag.sh <commit sha>}"
images="moc-api moc-api-video moc-web"
base="$(TZ=Asia/Kolkata date +v%Y.%m.%d)"
tag="$base"
n=1
while docker image inspect "moc-api:$tag" >/dev/null 2>&1; do
  n=$((n + 1))
  tag="$base-$n"
done
for image in $images; do
  docker image inspect "$image:$sha" >/dev/null || { echo "tag: $image:$sha was not built" >&2; exit 1; }
  docker tag "$image:$sha" "$image:$tag"
done
echo "$tag"
