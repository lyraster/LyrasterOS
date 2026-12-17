#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Install LyrasterOS LYR-EX Amaryllis packages on Alpine Linux 3.22 (x86_64 + aarch64).
set -eu

apk add --no-cache \
    gcompat \
    libstdc++ \
    libgcc \
    libatomic \
    shadow \
    sudo \
    util-linux \
    procps-ng \
    findutils \
    diffutils \
    bash \
    curl \
    wget \
    less \
    openssh-client \
    tzdata \
    ca-certificates \
    musl-locales \
    ncurses \
    pinentry \
    tar \
    zstd \
    xz \
    bzip2 \
    unzip \
    zip \
    bc \
    lsof \
    musl-utils \
    which \
    iputils \
    iproute2 \
    rsync \
    tree \
    libcap \
    coreutils \
    zsh \
    fish \
    fastfetch \
    neovim \
    yazi \
    btop \
    git \
    ripgrep \
    fd \
    fzf \
    jq \
    tmux \
    file
