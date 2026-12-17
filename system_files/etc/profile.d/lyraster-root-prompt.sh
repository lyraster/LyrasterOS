# SPDX-License-Identifier: GPL-3.0-or-later
# LyrasterOS interactive root Bash prompt (rose-red #e57a8a) and aliases.
# Sourced by /etc/profile (su -, sudo -i) and /etc/bashrc (su, sudo -s).

if [ -n "${BASH_VERSION:-}" ] && [ "$(id -u)" -eq 0 ]; then
    case "$-" in
        *i*)
            if [ -n "${CONTAINER_ID:-}" ]; then
                PS1="\[\033[38;2;229;122;138m\]◆ \[\033[1m\]\u@${CONTAINER_ID}\[\033[0m\] \[\033[38;2;155;148;172m\]·\[\033[0m\] \[\033[38;2;226;168;107m\]\w\[\033[0m\]\n\[\033[1;38;2;229;122;138m\]# \[\033[0m\]"
            else
                PS1='\[\033[38;2;229;122;138m\]◆ \[\033[1m\]\u@\h\[\033[0m\] \[\033[38;2;155;148;172m\]·\[\033[0m\] \[\033[38;2;226;168;107m\]\w\[\033[0m\]\n\[\033[1;38;2;229;122;138m\]# \[\033[0m\]'
            fi
            alias ls='ls --color=auto'
            alias ll='ls -lah'
            alias grep='grep --color=auto'
            ;;
    esac
fi
