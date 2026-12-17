#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=build_files/sources.env
source "${SCRIPT_DIR}/sources.env"

# Enable core systemd services and graphical boot target
systemctl enable -f greetd.service
systemctl enable NetworkManager.service
systemctl enable bluetooth.service
systemctl enable firewalld.service
systemctl enable power-profiles-daemon.service
systemctl enable switcheroo-control.service
systemctl enable qemu-guest-agent.service
systemctl enable lyraster-os-release-sync.service
systemctl enable lyraster-firstboot-autologin.service
systemctl set-default graphical.target

# Enable lyraster-switcher user daemon globally (both /usr/lib for OTA-immutable
# deployments and /etc via systemctl --global enable)
mkdir -p /usr/lib/systemd/user/graphical-session.target.wants
ln -sf ../lyraster-switcher.service /usr/lib/systemd/user/graphical-session.target.wants/lyraster-switcher.service
systemctl --global enable lyraster-switcher.service

# Default new-user login shell to zsh
if [ -f /etc/default/useradd ]; then
    if grep -q '^SHELL=' /etc/default/useradd; then
        sed -i 's|^SHELL=.*|SHELL=/usr/bin/zsh|' /etc/default/useradd
    else
        echo 'SHELL=/usr/bin/zsh' >> /etc/default/useradd
    fi
else
    printf 'SHELL=/usr/bin/zsh\n' > /etc/default/useradd
fi

# Verify vendored Flathub repo descriptor in immutable /usr so lyraster-session-init
# seeds a single unified --user Flathub remote offline without touching /var/lib/flatpak
# or creating a conflicting system-wide remote in /etc/flatpak/remotes.d.
test -f /usr/share/lyraster/flathub.flatpakrepo
printf '%s  %s\n' "${FLATHUB_REPO_SHA256}" /usr/share/lyraster/flathub.flatpakrepo | sha256sum -c -
rm -f /etc/flatpak/remotes.d/flathub.flatpakrepo

# Set Lyraster Plymouth boot theme and rebuild bootc initramfs (--no-hostonly)
plymouth-set-default-theme lyraster
mapfile -t kvers < <(find /usr/lib/modules -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | sort -V)
if [ "${#kvers[@]}" -eq 0 ]; then
    echo "Error: no kernel module directory found in /usr/lib/modules" >&2
    exit 1
fi
if [ "${#kvers[@]}" -gt 1 ]; then
    echo "Warning: multiple kernel directories in /usr/lib/modules: ${kvers[*]}" >&2
fi
kver="${kvers[-1]}"
env DRACUT_NO_XATTR=1 dracut --no-hostonly -vf "/usr/lib/modules/$kver/initramfs.img" "$kver"

# Refresh hicolor icon cache for preinstalled and custom LyrasterOS icons
gtk-update-icon-cache -f /usr/share/icons/hicolor || true
gtk4-update-icon-cache -f /usr/share/icons/hicolor || true
