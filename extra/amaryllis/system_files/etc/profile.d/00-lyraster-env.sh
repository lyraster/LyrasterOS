# SPDX-License-Identifier: GPL-3.0-or-later
# LyrasterOS LYR-EX Amaryllis environment defaults (POSIX-safe).

export LANG="${LANG:-C.UTF-8}"
if [ "${TERM:-}" = "xterm" ]; then
    export TERM="xterm-256color"
fi
export EDITOR="${EDITOR:-nvim}"
export VISUAL="${VISUAL:-nvim}"
export PAGER="${PAGER:-less}"
export COLORTERM="${COLORTERM:-truecolor}"
export ENV="${ENV:-/etc/ashrc}"
