# LyrasterOS Zsh Configuration — Fast & Minimal

export EDITOR="${EDITOR:-nvim}"
export VISUAL="${VISUAL:-nvim}"
export PAGER="${PAGER:-less}"

# Activate Homebrew automatically if installed via Lyraster Curated
if [ -x /home/linuxbrew/.linuxbrew/bin/brew ]; then
  eval "$(/home/linuxbrew/.linuxbrew/bin/brew shellenv)"
fi

HISTFILE="${HOME}/.zsh_history"
HISTSIZE=10000
SAVEHIST=10000
setopt APPEND_HISTORY
setopt SHARE_HISTORY
setopt HIST_IGNORE_DUPS
setopt HIST_IGNORE_SPACE
setopt HIST_REDUCE_BLANKS
setopt AUTO_CD
setopt INTERACTIVE_COMMENTS

bindkey -e
autoload -Uz compinit up-line-or-beginning-search down-line-or-beginning-search
mkdir -p "${XDG_CACHE_HOME:-$HOME/.cache}"
compinit -d "${XDG_CACHE_HOME:-$HOME/.cache}/zcompdump"

zle -N up-line-or-beginning-search
zle -N down-line-or-beginning-search
bindkey '^[[A' up-line-or-beginning-search
bindkey '^[[B' down-line-or-beginning-search
bindkey '^[[H' beginning-of-line
bindkey '^[[F' end-of-line
bindkey '^[[3~' delete-char

# Optical Observatory / Conservatory adaptive prompt (uses Kitty ANSI palette)
setopt PROMPT_SUBST
if [[ -n "${CONTAINER_ID:-}" ]]; then
  PROMPT=$'%F{magenta}◆%f %B%n%b%F{8}@${CONTAINER_ID} · %f%F{yellow}%~%f\n%F{magenta}❯%f '
else
  PROMPT=$'%F{magenta}◆%f %B%n%b%F{8}@%m · %f%F{yellow}%~%f\n%F{magenta}❯%f '
fi
RPROMPT='%F{8}%(?..exit %? )%f'

alias ls='ls --color=auto'
alias ll='ls -lah'
alias la='ls -A'
alias grep='grep --color=auto'
alias vi='nvim'
alias vim='nvim'
alias ff='fastfetch'
