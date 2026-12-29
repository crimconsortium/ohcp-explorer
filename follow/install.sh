#!/usr/bin/env bash
# Sets up the daily look at the old OHCP site on this Linux computer. It reports edits made there and copies nothing. Safe to run again.
# Needs the GitHub command line (gh), signed in as the owner, once, to register one narrow key for each of the two repositories.
set -euo pipefail
H="${EXPLORER_FOLLOW_HOME:-$HOME/.local/share/ohcp-follow}"; O=crimconsortium
mkdir -p "$H/keys"; chmod 700 "$H" "$H/keys"
gh api meta -q '.ssh_keys[]' | sed 's/^/github.com /' > "$H/known_hosts"
for p in explorer:ohcp-explorer dataset:criminologystories; do
  n=${p%%:*}; r=${p#*:}; k="$H/keys/$n"
  only=true; [ "$n" = explorer ] && only=false      # it writes nowhere but its own report, on Explorer's follow-status branch
  if [ ! -f "$k" ]; then
    ssh-keygen -q -t ed25519 -N "" -C "ohcp-follow on $(hostname)" -f "$k"
    gh api "repos/$O/$r/keys" -f title="Daily transcript check ($(hostname))" -f key="$(cat "$k.pub")" -F read_only=$only -q .id >/dev/null
  fi
  S="ssh -i $k -o IdentitiesOnly=yes -o IdentityAgent=none -o UserKnownHostsFile=$H/known_hosts"
  [ -d "$H/$n/.git" ] || GIT_SSH_COMMAND="$S" git clone -q "git@github.com:$O/$r.git" "$H/$n"
  git -C "$H/$n" config core.sshCommand "$S"
  git -C "$H/$n" config user.name "CrimConsortium transcript sync"
  git -C "$H/$n" config user.email "60745015+crimconsortium@users.noreply.github.com"
done
[ -x "$H/venv/bin/python" ] || python3 -m venv "$H/venv"
"$H/venv/bin/pip" install -q -e "$H/explorer[follow]"
U="$HOME/.config/systemd/user"; mkdir -p "$U"
cat > "$U/ohcp-follow.service" <<S
[Unit]
Description=Look at the old OHCP site for edits
StartLimitIntervalSec=12h
StartLimitBurst=4
[Service]
Type=oneshot
Environment=EXPLORER_FOLLOW_HOME=$H
ExecStart=$H/venv/bin/explorer follow
Restart=on-failure
RestartSec=20min
Nice=10
S
cat > "$U/ohcp-follow.timer" <<S
[Unit]
Description=Daily look at the old OHCP site
[Timer]
OnCalendar=*-*-* 06:30
Persistent=true
RandomizedDelaySec=10min
[Install]
WantedBy=timers.target
S
systemctl --user daemon-reload
systemctl --user enable --now ohcp-follow.timer
echo "Set up in $H"
