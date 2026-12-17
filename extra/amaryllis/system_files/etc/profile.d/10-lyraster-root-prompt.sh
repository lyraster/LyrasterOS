# SPDX-License-Identifier: GPL-3.0-or-later
# LyrasterOS interactive Bash & BusyBox ash login prompt (2-line Observatory) and aliases.

case "$-" in
    *i*) ;;
    *) return 0 2>/dev/null || exit 0 ;;
esac

if [ -n "${BASH_VERSION:-}" ]; then
    if [ -n "${CONTAINER_ID:-}" ]; then
        _LYR_PS1_HOST="${CONTAINER_ID}"
    else
        _LYR_BASH_H="${HOSTNAME:-$(uname -n)}"
        _LYR_BASH_H="${_LYR_BASH_H%%.*}"
        if printf '%s\n' "$_LYR_BASH_H" | grep -Eq '^([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}|[0-9a-fA-F]{12,})$'; then
            _LYR_PS1_HOST='lyrasteros'
        else
            _LYR_PS1_HOST='\h'
        fi
        unset _LYR_BASH_H
    fi

    if [ "$(id -u)" -eq 0 ]; then
        PS1="\[\033[38;2;229;122;138m\]◆ \[\033[1m\]\u\[\033[0m\]\[\033[38;2;123;113;150m\]@${_LYR_PS1_HOST}\[\033[0m\]  \[\033[38;2;226;168;107m\]\w\[\033[0m\]\n\[\033[1;38;2;229;122;138m\]# \[\033[0m\]"
    else
        PS1="\[\033[38;2;167;139;250m\]◆ \[\033[1;38;2;238;233;246m\]\u\[\033[0m\]\[\033[38;2;123;113;150m\]@${_LYR_PS1_HOST}\[\033[0m\]  \[\033[38;2;226;168;107m\]\w\[\033[0m\]\n\[\033[38;2;167;139;250m\]❯ \[\033[0m\]"
    fi
    unset _LYR_PS1_HOST

    alias ls='ls --color=auto'
    alias ll='ls -lah'
    alias la='ls -A'
    alias grep='grep --color=auto'
    alias vi='nvim'
    alias vim='nvim'
elif [ -z "${ZSH_VERSION:-}" ]; then
    if [ -r /etc/ashrc ]; then
        . /etc/ashrc
    fi
fi
