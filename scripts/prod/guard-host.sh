#!/usr/bin/env bash
# Production recipes run only on the server (slice 014, research R13; home-cloud D16): never on the
# development PC (Windows, or any WSL distro on it), and only with the server's real env file, mode 600.
set -eu
case "$(uname -s)" in
  MINGW* | MSYS* | CYGWIN*)
    echo "refused: production recipes never run on the development PC (Windows)" >&2
    exit 1
    ;;
esac
if grep -qi microsoft /proc/version 2>/dev/null; then
  echo "refused: production recipes never run on the development PC (WSL)" >&2
  exit 1
fi
env_file="${MOC_PROD_ENV_FILE:-/etc/moc/prod.env}"
if [ ! -f "$env_file" ]; then
  echo "refused: $env_file not found (copy infra/docker/.env.prod.example there and fill it in)" >&2
  exit 1
fi
mode="$(stat -c %a "$env_file")"
if [ "$mode" != "600" ]; then
  echo "refused: $env_file must be mode 600 (it is $mode): sudo chmod 600 $env_file" >&2
  exit 1
fi
