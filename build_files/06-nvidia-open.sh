#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Build and integrate NVIDIA open kernel modules (Turing / RTX 20+) on x86_64 Fedora bootc.
set -euo pipefail

ARCH="$(uname -m)"
if [ "$ARCH" != "x86_64" ]; then
    echo "Error: LyrasterOS NVIDIA Open variant is supported on x86_64 only (current: ${ARCH})." >&2
    exit 1
fi

# Detect exact installed kernel version in /usr/lib/modules
mapfile -t kvers < <(find /usr/lib/modules -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | sort -V)
if [ "${#kvers[@]}" -eq 0 ]; then
    echo "Error: no kernel module directory found in /usr/lib/modules" >&2
    exit 1
fi
KVER="${kvers[-1]}"
echo "==> Building NVIDIA open kernel modules for kernel ${KVER}"

# Ensure RPM Fusion Nonfree is enabled (inherited from base 01-packages.sh)
FEDORA_VER="$(rpm -E %fedora)"
if ! rpm -q rpmfusion-nonfree-release >/dev/null 2>&1; then
    dnf5 -y install \
        "https://mirrors.rpmfusion.org/free/fedora/rpmfusion-free-release-${FEDORA_VER}.noarch.rpm" \
        "https://mirrors.rpmfusion.org/nonfree/fedora/rpmfusion-nonfree-release-${FEDORA_VER}.noarch.rpm"
fi

# Instruct RPM Fusion akmod-nvidia (e.g. 620.xx, matching xorg-x11-drv-nvidia)
# to build the open kernel modules (kernel-open -> kernel via nvidia-kmod.spec)
mkdir -p /etc/rpm
printf '%%_with_kmod_nvidia_open 1\n' > /etc/rpm/macros.nvidia-kmod

# Install matching kernel-devel + toolchain + RPM Fusion NVIDIA driver & VA-API/Wayland stack
dnf5 -y install \
    "kernel-devel-${KVER}" \
    akmods \
    gcc \
    make \
    elfutils-libelf-devel \
    akmod-nvidia \
    xorg-x11-drv-nvidia \
    xorg-x11-drv-nvidia-cuda-libs \
    xorg-x11-drv-nvidia-power \
    egl-wayland \
    libva-nvidia-driver

# Enable Wayland suspend/resume VRAM preservation & dynamic power management services
systemctl enable nvidia-suspend.service nvidia-resume.service nvidia-hibernate.service
if [ -f /usr/lib/systemd/system/nvidia-powerd.service ]; then
    systemctl enable nvidia-powerd.service
fi

dump_akmods_logs() {
    for logf in /var/cache/akmods/akmods.log /var/cache/akmods/nvidia/*.log; do
        if [ -f "$logf" ]; then
            echo "=== ${logf} ===" >&2
            tail -n 120 "$logf" >&2
        fi
    done
}

# Compile kernel modules synchronously against the image's exact kernel version
if ! akmods --force --kernels "${KVER}"; then
    echo "Error: akmods failed for kernel ${KVER}" >&2
    dump_akmods_logs
    exit 1
fi

if ! find "/usr/lib/modules/${KVER}" -name 'nvidia*.ko*' | grep -q .; then
    echo "Error: no nvidia*.ko* kernel modules found under /usr/lib/modules/${KVER}" >&2
    dump_akmods_logs
    exit 1
fi

depmod -a "${KVER}"

# Rebuild initramfs (--no-hostonly) with nouveau blacklisted and NVIDIA modules ready
env DRACUT_NO_XATTR=1 dracut --no-hostonly -vf "/usr/lib/modules/${KVER}/initramfs.img" "${KVER}"

# Record GPU variant marker for `lyraster info` and `lyraster nvidia status`
mkdir -p /usr/share/lyraster
printf 'nvidia-open\n' > /usr/share/lyraster/gpu-variant

# Clean build & akmods caches for bootc container lint hygiene
rm -rf /var/cache/akmods/*
dnf5 clean all
