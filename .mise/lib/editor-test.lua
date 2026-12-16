require("config.keymaps")
local picker = vim.fn.maparg("<leader>mt", "n", false, true).callback
for _, name in ipairs({ "test", "format" }) do
  local finished = false
  vim.ui.select = function(items, _, choose)
    for _, item in ipairs(items) do
      if item.name == name then
        choose(item)
        local task = require("overseer").list_tasks({ recent_first = true })[1]
        task:subscribe("on_complete", function(_, status)
          finished = status
        end)
        return
      end
    end
  end
  picker()
  if not vim.wait(30000, function() return finished end) or finished ~= "SUCCESS" then
    print(name, finished, vim.v.errmsg)
    vim.cmd("cquit")
  end
end
if vim.v.errmsg ~= "" then
  print(vim.v.errmsg)
  vim.cmd("cquit")
end
