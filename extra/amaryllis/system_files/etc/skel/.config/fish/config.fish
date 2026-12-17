# SPDX-License-Identifier: GPL-3.0-or-later
# LyrasterOS LYR-EX Amaryllis Fish Configuration — Observatory Terminal

set -g fish_greeting
if test "$TERM" = "xterm"
    set -gx TERM xterm-256color
end
set -gx EDITOR nvim
set -gx VISUAL nvim
set -gx PAGER less
set -gx COLORTERM truecolor

if status is-interactive
    alias ls "ls --color=auto"
    alias ll "ls -lah"
    alias la "ls -A"
    alias grep "grep --color=auto"
    alias vi "nvim"
    alias vim "nvim"
end

function ff
    set -l cfg "$HOME/.config/fastfetch/config.jsonc"
    if set -q XDG_CONFIG_HOME
        set cfg "$XDG_CONFIG_HOME/fastfetch/config.jsonc"
    end
    if test -f "$cfg"
        fastfetch $argv
    else if test -f /usr/share/lyraster/fastfetch.jsonc
        fastfetch -c /usr/share/lyraster/fastfetch.jsonc $argv
    else
        fastfetch $argv
    end
end

function _lyraster_host
    if set -q CONTAINER_ID; and test -n "$CONTAINER_ID"
        echo -n "$CONTAINER_ID"
        return 0
    end
    set -l h (prompt_hostname)
    if string match -qr '^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$' -- "$h"
        echo -n "lyrasteros"
    else if string match -qr '^[0-9a-fA-F]{12,}$' -- "$h"
        echo -n "lyrasteros"
    else
        echo -n "$h"
    end
end

function _lyraster_git_branch
    set -l d "$PWD"
    while test -n "$d"
        if test -e "$d/.git"
            set -l b (git symbolic-ref --short HEAD 2>/dev/null; or git rev-parse --short HEAD 2>/dev/null)
            if test -n "$b"
                echo -n "$b"
            end
            return 0
        end
        if test "$d" = "/"
            break
        end
        set -l parent (string replace -r '/[^/]+$' '' -- "$d")
        if test -z "$parent"
            set parent "/"
        end
        if test "$parent" = "$d"
            break
        end
        set d "$parent"
    end
end

function fish_prompt
    set -l last_status $status
    set -l uid (id -u)
    set -l host (_lyraster_host)
    set -l branch (_lyraster_git_branch)

    if test "$uid" -eq 0
        set_color e57a8a
        echo -n "◆ "
        set_color --bold e57a8a
        echo -n "$USER"
        set_color normal
        set_color 7b7196
        echo -n "@$host"
        set_color normal
        echo -n "  "
        set_color e2a86b
        echo -n (prompt_pwd)
        if test -n "$branch"
            set_color normal
            echo -n "  "
            set_color c4b5fd
            echo -n "$branch"
        end
        set_color normal
        echo ""
        set_color --bold e57a8a
        echo -n "# "
        set_color normal
    else
        set_color a78bfa
        echo -n "◆ "
        set_color --bold eee9f6
        echo -n "$USER"
        set_color normal
        set_color 7b7196
        echo -n "@$host"
        set_color normal
        echo -n "  "
        set_color e2a86b
        echo -n (prompt_pwd)
        if test -n "$branch"
            set_color normal
            echo -n "  "
            set_color c4b5fd
            echo -n "$branch"
        end
        set_color normal
        echo ""
        if test $last_status -ne 0
            set_color e57a8a
        else
            set_color a78bfa
        end
        echo -n "❯ "
        set_color normal
    end
end

function fish_right_prompt
    set -l last_status $status
    if test $last_status -ne 0
        set_color 7b7196
        echo -n "exit $last_status "
        set_color normal
    end
end
