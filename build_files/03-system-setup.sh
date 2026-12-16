#!/usr/bin/env bash
set -euo pipefail

# Enable core systemd services and graphical boot target
systemctl enable -f greetd.service
systemctl enable NetworkManager.service
systemctl enable bluetooth.service
systemctl enable power-profiles-daemon.service
systemctl enable qemu-guest-agent.service
systemctl enable lyraster-firstboot-autologin.service
systemctl set-default graphical.target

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

# Configure Flathub declaratively without touching /var/lib/flatpak (bootc lint hygiene)
mkdir -p /etc/flatpak/remotes.d
curl -fsSL --retry 5 --retry-all-errors --retry-delay 2 \
    https://dl.flathub.org/repo/flathub.flatpakrepo \
    -o /etc/flatpak/remotes.d/flathub.flatpakrepo

# Set Lyraster Plymouth boot theme and rebuild bootc initramfs (--no-hostonly)
plymouth-set-default-theme lyraster
kver=$(ls /usr/lib/modules | head -n1)
test -n "$kver"
env DRACUT_NO_XATTR=1 dracut --no-hostonly -vf "/usr/lib/modules/$kver/initramfs.img" "$kver"

# Refresh hicolor icon cache for preinstalled and custom LyrasterOS icons
gtk-update-icon-cache -f /usr/share/icons/hicolor || true
gtk4-update-icon-cache -f /usr/share/icons/hicolor || true

# Clean caches and temporary runtime directories without removing RPM databases
rm -rf /var/cache/* /var/log/* /var/lib/dnf/* /tmp/* /var/tmp/*
