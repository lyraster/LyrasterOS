ARG FEDORA_VERSION=44

# ==============================================================================
# Stage 1: 3-Layer Incremental Niri v26.04 Builder
#   Layer 1 (deps):    Rust + Niri -devel packages (cached permanently)
#   Layer 2 (prepare): Upstream v26.04 tarball + ~300 crates pre-compiled (cached per version)
#   Layer 3 (build):   Apply patches/niri/*.patch + incremental cargo build (~15-25s!)
# ==============================================================================
FROM quay.io/fedora/fedora-bootc:${FEDORA_VERSION} AS niri-builder
COPY build_files/00-build-niri.sh /tmp/build_files/00-build-niri.sh
RUN chmod +x /tmp/build_files/00-build-niri.sh \
    && /tmp/build_files/00-build-niri.sh deps

COPY build_files/sources.env /tmp/build_files/sources.env
RUN /tmp/build_files/00-build-niri.sh prepare

COPY patches/niri/ /tmp/patches/niri/
RUN /tmp/build_files/00-build-niri.sh build

# ==============================================================================
# Stage 2: Final Immutable Fedora 44 bootc Desktop Image (zero Rust/gcc bloat)
# ==============================================================================
FROM quay.io/fedora/fedora-bootc:${FEDORA_VERSION}

# Layer 1: Base OS, desktop, COPR & RPM Fusion packages (isolated from other build_files)
COPY build_files/01-packages.sh /tmp/build_files/01-packages.sh
RUN chmod +x /tmp/build_files/01-packages.sh \
    && /tmp/build_files/01-packages.sh

# Layer 2: Pinned Clash Verge Rev (isolated from patches/ and system_files/)
COPY build_files/sources.env build_files/05-clash-verge.sh /tmp/build_files/
RUN chmod +x /tmp/build_files/05-clash-verge.sh \
    && /tmp/build_files/05-clash-verge.sh

# Layer 3: System files, fonts, branding, Plymouth & initramfs
COPY build_files/02-fonts-and-assets.sh build_files/03-system-setup.sh /tmp/build_files/
COPY system_files/ /
RUN chmod +x /tmp/build_files/02-fonts-and-assets.sh \
    /tmp/build_files/03-system-setup.sh \
    /usr/bin/lyraster \
    /usr/bin/lyraster-curated \
    /usr/bin/lyraster-about \
    /usr/libexec/lyraster-os-release-sync \
    /usr/libexec/lyraster-firstboot-autologin \
    /usr/libexec/lyraster-session-init \
    /usr/libexec/lyraster-niri-session \
    && /tmp/build_files/02-fonts-and-assets.sh \
    && /tmp/build_files/03-system-setup.sh \
    && rm -rf /tmp/build_files /var/cache/* /var/log/* /var/lib/dnf/* /tmp/* /var/tmp/*

# Layer 4: Overlay patched Niri binary last so patch edits skip 100% of Stage 2!
COPY --from=niri-builder /out/niri /usr/bin/niri

LABEL org.opencontainers.image.licenses="GPL-3.0-or-later"

RUN bootc container lint
