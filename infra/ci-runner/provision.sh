#!/usr/bin/env bash
# Rebuilds the self-hosted CI runner machine: the `moc-ci` WSL distro on the owner's Windows PC.
#
# From Windows:
#   wsl --install Ubuntu-24.04 --name moc-ci --location "$env:USERPROFILE\WSL\moc-ci" --no-launch
#   Get-Content infra\ci-runner\provision.sh -Raw | wsl -d moc-ci -u root -- bash -s -- <runner-version> <runner-sha256>
#   wsl --terminate moc-ci
# Then, as user `runner`, in ~/actions-runner:
#   ./config.sh --unattended --url https://github.com/malaydpr2008/malay-online-classes \
#     --token <registration token> --name dev-pc --labels dev-pc --work _work --replace
# And as root: ./svc.sh install runner, then add a drop-in for the service before ./svc.sh start:
#   /etc/systemd/system/$(cat .service).d/ci.conf
#     [Service]
#     ExecStartPre=-/usr/bin/sudo -u runner /usr/local/bin/ci-clean.sh
#     # WSL's virtual GPU freezes video in Playwright WebKit (about 5 of 6 plays), and CI doesn't need it.
#     InaccessiblePaths=-/dev/dxg
#
# WSL stops an idle distro, so Windows needs something attached to it after login: a Startup-folder script
# that runs `wsl.exe -d moc-ci -u runner --exec /bin/sleep infinity` in a hidden window.
set -euo pipefail
RUNNER_VERSION="$1"
RUNNER_SHA="$2"
export DEBIAN_FRONTEND=noninteractive

# --- isolation: no Windows drives, no Windows programs, systemd for services
cat > /etc/wsl.conf <<'EOF'
[boot]
systemd=true

[automount]
enabled=false
mountFsTab=false

[interop]
enabled=false
appendWindowsPath=false

[user]
default=runner
EOF

# --- Lighthouse's chrome-launcher treats WSL as "use the Windows Chrome" and fails to find it. Its is-wsl
# check returns false inside Docker, which it detects from this file, so it uses the Linux Chrome below.
touch /.dockerenv

# --- user
id runner >/dev/null 2>&1 || useradd -m -s /bin/bash runner
echo 'runner ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/90-runner
chmod 440 /etc/sudoers.d/90-runner

# --- base tools (the basics GitHub's ubuntu-latest image provides)
apt-get update -q
apt-get install -y -q --no-install-recommends \
  ca-certificates curl git jq unzip zip tar gzip xz-utils build-essential \
  python3 python3-venv ffmpeg sudo gnupg lsb-release psmisc

# --- Google Chrome (Lighthouse needs it; ubuntu-latest has it preinstalled)
curl -fsSL https://dl.google.com/linux/linux_signing_key.pub | gpg --dearmor --yes -o /etc/apt/keyrings/google-chrome.gpg
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/google-chrome.gpg] https://dl.google.com/linux/chrome/deb/ stable main" \
  > /etc/apt/sources.list.d/google-chrome.list

# --- Docker Engine, from Docker's own package source
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" \
  > /etc/apt/sources.list.d/docker.list
apt-get update -q
apt-get install -y -q docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin google-chrome-stable
mkdir -p /etc/docker
cat > /etc/docker/daemon.json <<'EOF'
{ "log-driver": "json-file", "log-opts": { "max-size": "10m", "max-file": "2" } }
EOF
usermod -aG docker runner

# --- cleanup between jobs: one runner reuses this machine, so each job must leave nothing behind
cat > /usr/local/bin/ci-clean.sh <<'EOF'
#!/usr/bin/env bash
# Runs after every job. Keeps downloaded images and tools (they make CI fast), removes everything else.
docker ps -aq | xargs -r docker rm -f >/dev/null 2>&1
docker volume prune -af >/dev/null 2>&1
docker network prune -f >/dev/null 2>&1
docker image prune -f >/dev/null 2>&1
sudo rm -rf /tmp/mediaroot /tmp/video-originals /tmp/api.log /tmp/media.log /tmp/schema.yml
# C: is small: past 20 GB used inside this distro, drop all Docker caches and old browser/tool downloads
used_gb=$(df --output=used -BG / | tail -1 | tr -dc '0-9')
if [ "${used_gb:-0}" -gt 20 ]; then
  echo "ci-clean: ${used_gb} GB used, clearing caches"
  docker system prune -af >/dev/null 2>&1
  rm -rf "$HOME/.cache/ms-playwright" "$HOME/.cache/uv" "$HOME/.local/share/pnpm/store"
fi
exit 0
EOF
chmod 755 /usr/local/bin/ci-clean.sh

# --- runner program, checksum verified
sudo -u runner mkdir -p /home/runner/actions-runner
cd /home/runner/actions-runner
TAR="actions-runner-linux-x64-${RUNNER_VERSION}.tar.gz"
sudo -u runner curl -fsSL -o "$TAR" "https://github.com/actions/runner/releases/download/v${RUNNER_VERSION}/${TAR}"
echo "${RUNNER_SHA}  ${TAR}" | sha256sum -c -
sudo -u runner tar xzf "$TAR"
rm -f "$TAR"
./bin/installdependencies.sh >/dev/null
echo "ACTIONS_RUNNER_HOOK_JOB_COMPLETED=/usr/local/bin/ci-clean.sh" | sudo -u runner tee -a .env >/dev/null
echo "provision OK: $(docker --version)"
