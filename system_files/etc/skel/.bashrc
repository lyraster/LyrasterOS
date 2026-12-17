# SPDX-License-Identifier: GPL-3.0-or-later
# LyrasterOS Bash Configuration

if [ -f /etc/bashrc ]; then
    . /etc/bashrc
fi

# Activate Homebrew automatically if installed via Lyraster Curated
if [ -x /home/linuxbrew/.linuxbrew/bin/brew ]; then
    eval "$(/home/linuxbrew/.linuxbrew/bin/brew shellenv)"
fi

case "$-" in
    *i*)
        if [ "$(id -u)" -ne 0 ]; then
            if [ -n "${CONTAINER_ID:-}" ]; then
                PS1="\[\033[35m\]◆ \[\033[1;39m\]\u\[\033[0m\]\[\033[90m\]@${CONTAINER_ID} · \[\033[0m\]\[\033[33m\]\w\[\033[0m\]\n\[\033[35m\]❯ \[\033[0m\]"
            else
                PS1='\[\033[35m\]◆ \[\033[1;39m\]\u\[\033[0m\]\[\033[90m\]@\h · \[\033[0m\]\[\033[33m\]\w\[\033[0m\]\n\[\033[35m\]❯ \[\033[0m\]'
            fi
            alias ls='ls --color=auto'
            alias ll='ls -lah'
            alias la='ls -A'
            alias grep='grep --color=auto'
            alias vi='nvim'
            alias vim='nvim'
            alias ff='fastfetch'
        fi
        ;;
esac
