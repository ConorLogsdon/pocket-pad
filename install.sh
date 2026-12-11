#!/bin/bash
# Installs the bridge as a systemd user service. No root needed: the user must be able
# to read /dev/input/event* (the "input" group) and write /dev/uinput (SteamOS grants both).
set -e
here="$(cd "$(dirname "$0")" && pwd)"
mkdir -p ~/.local/share/pocket-pad ~/.config/systemd/user
install -m 755 "$here/pocket-pad.py" ~/.local/share/pocket-pad/
install -m 644 "$here/pocket-pad.service" ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now pocket-pad.service
echo "Installed. Log: journalctl --user -u pocket-pad -f"
