require("config.keymaps")
local picker = vim.fn.maparg("<leader>mt", "n", false, true).callback
for _, name in ipairs({ "test", "format" }) do
  local selected
  vim.ui.select = function(items, _, choose)
    for _, item in ipairs(items) do
      if item.name == name then
        choose(item)
        for _, task in ipairs(require("overseer").list_tasks()) do
          if task.name == "mise run " .. name then
            selected = task
            break
          end
        end
        return
      end
    end
  end
  picker()
  if not vim.wait(30000, function() return selected and selected:is_complete() end) or selected.status ~= "SUCCESS" then
    print(name, selected and selected.status, vim.v.errmsg)
    vim.cmd("cquit")
  end
end
if vim.v.errmsg ~= "" then
  print(vim.v.errmsg)
  vim.cmd("cquit")
end
