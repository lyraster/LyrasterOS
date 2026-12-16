-- SPDX-License-Identifier: GPL-3.0-or-later
-- LyrasterOS (LYR-EX Amaryllis) minimal Observatory Neovim configuration.
-- Zero-network, zero-plugin-manager, instant-boot defaults.

local opt = vim.opt

opt.termguicolors = true
opt.number = true
opt.relativenumber = true
opt.cursorline = true
opt.ignorecase = true
opt.smartcase = true
opt.expandtab = true
opt.shiftwidth = 2
opt.tabstop = 2
opt.signcolumn = "yes"
opt.mouse = "a"
opt.updatetime = 250

local function apply_observatory_highlights()
  local hl = vim.api.nvim_set_hl

  -- Transparent canvas so Observatory terminal background / translucency shows cleanly
  hl(0, "Normal", { fg = "#eee9f6", bg = "NONE" })
  hl(0, "NormalNC", { fg = "#eee9f6", bg = "NONE" })
  hl(0, "SignColumn", { bg = "NONE" })
  hl(0, "EndOfBuffer", { fg = "#7b7196", bg = "NONE" })

  -- Chrome, surfaces & selection
  hl(0, "NormalFloat", { fg = "#eee9f6", bg = "#141121" })
  hl(0, "FloatBorder", { fg = "#7b7196", bg = "#141121" })
  hl(0, "LineNr", { fg = "#7b7196" })
  hl(0, "CursorLineNr", { fg = "#e2a86b", bold = true })
  hl(0, "CursorLine", { bg = "#191529" })
  hl(0, "Visual", { bg = "#2c1f4d" })
  hl(0, "StatusLine", { fg = "#eee9f6", bg = "#141121" })
  hl(0, "StatusLineNC", { fg = "#7b7196", bg = "#0d0b15" })
  hl(0, "WinSeparator", { fg = "#7b7196", bg = "NONE" })
  hl(0, "Search", { fg = "#0d0b15", bg = "#e2a86b" })
  hl(0, "IncSearch", { fg = "#0d0b15", bg = "#c4b5fd", bold = true })
  hl(0, "CurSearch", { fg = "#0d0b15", bg = "#e2a86b", bold = true })
  hl(0, "Pmenu", { fg = "#eee9f6", bg = "#141121" })
  hl(0, "PmenuSel", { fg = "#eee9f6", bg = "#2c1f4d" })

  -- Restrained Observatory syntax & diagnostics
  hl(0, "Comment", { fg = "#7b7196", italic = true })
  hl(0, "Keyword", { fg = "#a78bfa" })
  hl(0, "Statement", { fg = "#a78bfa" })
  hl(0, "Function", { fg = "#c4b5fd" })
  hl(0, "String", { fg = "#8fc4a0" })
  hl(0, "Constant", { fg = "#e2a86b" })
  hl(0, "Number", { fg = "#e2a86b" })
  hl(0, "Type", { fg = "#c4b5fd" })
  hl(0, "DiagnosticError", { fg = "#e57a8a" })
  hl(0, "DiagnosticWarn", { fg = "#e2a86b" })
  hl(0, "DiagnosticInfo", { fg = "#a78bfa" })
  hl(0, "DiagnosticHint", { fg = "#8fc4a0" })
end

apply_observatory_highlights()

vim.api.nvim_create_autocmd("ColorScheme", {
  group = vim.api.nvim_create_augroup("LyrasterObservatory", { clear = true }),
  callback = apply_observatory_highlights,
})
