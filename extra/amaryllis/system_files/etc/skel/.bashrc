# SPDX-License-Identifier: GPL-3.0-or-later
# LyrasterOS LYR-EX Amaryllis interactive Bash configuration (non-login & login).

case "$-" in
    *i*) ;;
    *) return ;;
esac

if [ "${TERM:-}" = "xterm" ]; then
    export TERM="xterm-256color"
fi
export EDITOR="${EDITOR:-nvim}"
export VISUAL="${VISUAL:-nvim}"
export PAGER="${PAGER:-less}"
export COLORTERM="${COLORTERM:-truecolor}"

if [ -r /etc/profile.d/10-lyraster-root-prompt.sh ]; then
    . /etc/profile.d/10-lyraster-root-prompt.sh
else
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
fi

alias ls='ls --color=auto'
alias ll='ls -lah'
alias la='ls -A'
alias grep='grep --color=auto'
alias vi='nvim'
alias vim='nvim'

ff() {
    if [ -f "${XDG_CONFIG_HOME:-$HOME/.config}/fastfetch/config.jsonc" ]; then
        fastfetch "$@"
    elif [ -f /usr/share/lyraster/fastfetch.jsonc ]; then
        fastfetch -c /usr/share/lyraster/fastfetch.jsonc "$@"
    else
        fastfetch "$@"
    fi
}
