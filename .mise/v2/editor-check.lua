-- Exercise a clean editor without a plugin cache, network or private settings.
local function check()
  local dir = vim.fn.expand("~/.config/")
  local function json(path)
    return vim.json.decode(table.concat(vim.fn.readfile(dir .. path), "\n"))
  end
  local snippets = json("nvim/snippets/python.json")
  assert(vim.deep_equal(snippets, json("zed/snippets/python.json")))
  for _, item in pairs(snippets) do
    vim.cmd("enew!")
    vim.snippet.expand(table.concat(item.body, "\n"))
    assert(vim.api.nvim_buf_line_count(0) == 2)
    assert(not vim.api.nvim_get_current_line():find("${", 1, true))
    vim.snippet.stop()
  end
  dofile(vim.fn.expand("~/.local/state/dots/servers/servers.lua"))
  for _, name in ipairs({ "rust_analyzer", "ts_ls", "pyright" }) do
    assert(vim.lsp.config[name].cmd[1])
  end
  dofile(vim.fn.expand("~/.config/nvim/lua/config/keymaps.lua"))
  for _, key in ipairs({ "mt", "mr", "md" }) do
    assert(vim.fn.maparg("<leader>" .. key, "n", false, true).callback)
  end
end
local ok, err = pcall(check)
if not ok then
  print(err)
  vim.cmd("cquit")
end
vim.cmd("qa!")
