# SPDX-License-Identifier: GPL-3.0-or-later
# LyrasterOS interactive root Bash prompt (2-line Observatory rose-red) and aliases.

if [ -n "${BASH_VERSION:-}" ] && [ "$(id -u)" -eq 0 ]; then
    case "$-" in
        *i*)
            _LYR_BASH_H="${HOSTNAME:-$(uname -n)}"
            _LYR_BASH_H="${_LYR_BASH_H%%.*}"
            if printf '%s\n' "$_LYR_BASH_H" | grep -Eq '^([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}|[0-9a-fA-F]{12,})$'; then
                _LYR_PS1_HOST='lyrasteros'
            else
                _LYR_PS1_HOST='\h'
            fi
            unset _LYR_BASH_H
            PS1="\[\033[38;2;229;122;138m\]◆ \[\033[1m\]\u\[\033[0m\]\[\033[38;2;123;113;150m\]@${_LYR_PS1_HOST}\[\033[0m\]  \[\033[38;2;226;168;107m\]\w\[\033[0m\]\n\[\033[1;38;2;229;122;138m\]# \[\033[0m\]"
            unset _LYR_PS1_HOST
            alias ls='ls --color=auto'
            alias ll='ls -lah'
            alias grep='grep --color=auto'
            ;;
    esac
fi
