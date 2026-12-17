#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Configure LyrasterOS LYR-EX Amaryllis container/machine users, sudoers, and dotfiles.
set -euo pipefail

# Ensure CLI executable and shell init permissions
chmod 0755 /usr/bin/lyraster
chmod 0644 /etc/profile.d/*.sh 2>/dev/null || true
chmod 0644 /etc/ashrc 2>/dev/null || true

# Ensure /etc/shells lists all installed shells and shadow useradd defaults to /bin/zsh
# (Apple `container machine create` invokes useradd to provision the host-mirrored user)
cat > /etc/shells <<'EOF'
/bin/sh
/bin/ash
/bin/bash
/bin/zsh
/usr/bin/fish
EOF
chmod 0644 /etc/shells
useradd -D -s /bin/zsh

# Mirror canonical fastfetch config into /usr/share/lyraster for Distrobox host-$HOME users
mkdir -p /usr/share/lyraster
if [ -f /etc/skel/.config/fastfetch/config.jsonc ]; then
    cp /etc/skel/.config/fastfetch/config.jsonc /usr/share/lyraster/fastfetch.jsonc
    chmod 0644 /usr/share/lyraster/fastfetch.jsonc
fi

# Passwordless sudo for wheel group
mkdir -p /etc/sudoers.d
printf '%%wheel ALL=(ALL:ALL) NOPASSWD: ALL\n' > /etc/sudoers.d/wheel
chmod 0440 /etc/sudoers.d/wheel
visudo -cf /etc/sudoers.d/wheel

# Create non-root default user vega (uid=1000, gid=1000, wheel, /bin/zsh)
if ! getent group vega >/dev/null 2>&1; then
    groupadd -g 1000 vega
fi
if ! id -u vega >/dev/null 2>&1; then
    useradd -m -u 1000 -g 1000 -G wheel -s /bin/zsh -d /home/vega -k /etc/skel vega
fi

# Seed /home/vega and /root from /etc/skel
mkdir -p /home/vega /root
cp -a /etc/skel/. /home/vega/
chown -R vega:vega /home/vega

cp -a /etc/skel/. /root/
chown -R root:root /root

# Set root login shell to /bin/zsh while keeping /bin/sh POSIX untouched
usermod -s /bin/zsh root

# Clean apk cache
rm -rf /var/cache/apk/*
