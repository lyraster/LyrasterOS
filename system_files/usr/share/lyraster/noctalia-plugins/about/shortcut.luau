-- SPDX-License-Identifier: GPL-3.0-or-later
-- LyrasterOS Control Center shortcut tile: opens About LyrasterOS.

local function currentLocale(): string
    local keys = { "LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE" }
    for _, key in ipairs(keys) do
        local val = noctalia.getenv(key)
        if type(val) == "string" and val ~= "" then
            return val
        end
    end
    return ""
end

local function isChinese(): boolean
    return string.sub(string.lower(currentLocale()), 1, 2) == "zh"
end

shortcut.setLabel(isChinese() and "关于系统" or "About")
shortcut.setIcon("info-circle", "info-circle")
shortcut.setActive(false)
shortcut.setEnabled(true)

function onClick()
    noctalia.runAsync({ "/usr/bin/lyraster-about" })
    pcall(noctalia.togglePanel, "control-center")
end
