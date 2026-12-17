ARG FEDORA_VERSION=44
FROM quay.io/fedora/fedora-bootc:${FEDORA_VERSION}

COPY build_files/ /tmp/build_files/
RUN chmod +x /tmp/build_files/*.sh \
    && /tmp/build_files/01-packages.sh \
    && /tmp/build_files/05-clash-verge.sh

COPY system_files/ /
RUN chmod +x /usr/bin/lyraster \
    /usr/bin/lyraster-curated \
    /usr/bin/lyraster-about \
    /usr/bin/lyraster-switcher \
    /usr/libexec/lyraster-os-release-sync \
    /usr/libexec/lyraster-firstboot-autologin \
    /usr/libexec/lyraster-session-init \
    /usr/libexec/lyraster-niri-session \
    && /tmp/build_files/02-fonts-and-assets.sh \
    && /tmp/build_files/03-system-setup.sh \
    && rm -rf /tmp/build_files /var/cache/* /var/log/* /var/lib/dnf/* /tmp/* /var/tmp/*

LABEL org.opencontainers.image.licenses="GPL-3.0-or-later"

RUN bootc container lint
