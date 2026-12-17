# SPDX-License-Identifier: GPL-3.0-or-later
# LyrasterOS LYR-EX Amaryllis Zsh Configuration — Observatory Terminal

if [[ "${TERM:-}" == "xterm" ]]; then
  export TERM="xterm-256color"
fi
export EDITOR="${EDITOR:-nvim}"
export VISUAL="${VISUAL:-nvim}"
export PAGER="${PAGER:-less}"
export COLORTERM="${COLORTERM:-truecolor}"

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
mkdir -p "${XDG_CACHE_HOME:-$HOME/.cache}"
autoload -Uz compinit up-line-or-beginning-search down-line-or-beginning-search
compinit -d "${XDG_CACHE_HOME:-$HOME/.cache}/zcompdump"

zle -N up-line-or-beginning-search
zle -N down-line-or-beginning-search
bindkey '^[[A' up-line-or-beginning-search
bindkey '^[[B' down-line-or-beginning-search
bindkey '^[[H' beginning-of-line
bindkey '^[[F' end-of-line
bindkey '^[[3~' delete-char

# Display Distrobox $CONTAINER_ID when set; otherwise collapse UUID / 12+ hex
# container IDs to "lyrasteros" while preserving custom hostnames.
_lyraster_host() {
  if [[ -n "${CONTAINER_ID:-}" ]]; then
    printf '%s' "${CONTAINER_ID}"
    return 0
  fi
  local h="${HOST%%.*}"
  if [[ "$h" =~ '^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$' ]] \
     || [[ "$h" =~ '^[0-9a-fA-F]{12,}$' ]]; then
    printf 'lyrasteros'
  else
    printf '%s' "$h"
  fi
}

# Lightweight git branch indicator (zero forks outside git repositories).
_lyraster_git_branch() {
  local d="$PWD"
  while [[ -n "$d" ]]; do
    if [[ -e "$d/.git" ]]; then
      local b
      b="$(git symbolic-ref --short HEAD 2>/dev/null || git rev-parse --short HEAD 2>/dev/null)" || return 0
      [[ -n "$b" ]] && printf '  %%F{#c4b5fd}%s%%f' "$b"
      return 0
    fi
    [[ "$d" == "/" ]] && break
    d="${d:h}"
  done
}

_LYR_HOST="$(_lyraster_host)"

# Clean 2-line UID-aware Observatory prompt
setopt PROMPT_SUBST
if (( EUID == 0 )); then
  PROMPT='%F{#e57a8a}◆ %B%n%b%f%F{#7b7196}@${_LYR_HOST}%f  %F{#e2a86b}%~%f$(_lyraster_git_branch)'$'\n''%B%F{#e57a8a}#%f%b '
else
  PROMPT='%F{#a78bfa}◆%f %B%F{#eee9f6}%n%f%b%F{#7b7196}@${_LYR_HOST}%f  %F{#e2a86b}%~%f$(_lyraster_git_branch)'$'\n''%(?.%F{#a78bfa}.%F{#e57a8a})❯%f '
fi
RPROMPT='%F{#7b7196}%(?..exit %? )%f'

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
