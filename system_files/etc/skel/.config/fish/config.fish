# LyrasterOS Fish Configuration — Minimal Optical Prompt

set -g fish_greeting
set -gx EDITOR nvim
set -gx VISUAL nvim

# Activate Homebrew automatically if installed via Lyraster Curated
if test -x /home/linuxbrew/.linuxbrew/bin/brew
    eval (/home/linuxbrew/.linuxbrew/bin/brew shellenv)
end

if status is-interactive
    alias ll "ls -lah"
    alias la "ls -A"
    alias vi "nvim"
    alias vim "nvim"
    alias ff "fastfetch"
end

function fish_prompt
    set -l last_status $status
    set -l host (prompt_hostname)
    if set -q CONTAINER_ID; and test -n "$CONTAINER_ID"
        set host "$CONTAINER_ID"
    end
    set_color magenta
    echo -n "◆ "
    set_color normal
    echo -n "$USER"
    set_color brblack
    echo -n "@$host · "
    set_color yellow
    echo -n (prompt_pwd)
    if test $last_status -ne 0
        set_color red
        echo -n " [$last_status]"
    end
    echo ""
    set_color magenta
    echo -n "❯ "
    set_color normal
end
