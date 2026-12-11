#!/bin/bash
systemctl --user disable --now pocket-pad.service 2>/dev/null || true
rm -f ~/.config/systemd/user/pocket-pad.service
rm -rf ~/.local/share/pocket-pad
systemctl --user daemon-reload
echo "Removed."
