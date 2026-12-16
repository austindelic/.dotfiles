local keymap_set = vim.keymap.set
local opts = { noremap = true, silent = true }
keymap_set("n", "<leader>h", function() Snacks.dashboard.open() end, { desc = "Open mini starter" })

-- -------------------------------------
--  SYSTEM CLIPBOARD for yanking/pasting
-- -------------------------------------
keymap_set({ "n", "v" }, "y", '"+y', opts)
keymap_set("n", "p", '"+p', opts)
keymap_set("n", "P", '"+P', opts)

-- -------------------------------------
--  DELETE / CHANGE go to register a
--  (instead of overwriting system clipboard)
-- -------------------------------------
keymap_set({ "n", "v" }, "d", '"ad', opts)
keymap_set({ "n", "v" }, "c", '"ac', opts)
keymap_set({ "n", "v" }, "x", '"ax', opts)
keymap_set({ "n", "v" }, "s", '"as', opts)

-- Optional: capital versions too
keymap_set("n", "D", '"aD', opts)
keymap_set("n", "C", '"aC', opts)
keymap_set("n", "S", '"aS', opts)

-- Let mise handle trust. Never evaluate a task name in the shell.
vim.keymap.set("n", "<leader>mt", function()
  local cwd = vim.fn.getcwd()
  vim.system({ "mise", "tasks", "ls", "--no-global", "--json" }, { cwd = cwd, text = true }, vim.schedule_wrap(function(result)
    if result.code ~= 0 then
      vim.notify("Check project trust and mise configuration", vim.log.levels.WARN)
      return
    end
    vim.ui.select(vim.json.decode(result.stdout), {
      prompt = "Project task",
      format_item = function(item) return item.name end,
    }, function(task)
      if task and not task.name:match("^-") then
        require("overseer").new_task({ cmd = { "mise", "run", task.name }, cwd = cwd }):start()
      end
    end)
  end))
end, { desc = "Run mise task" })

-- Match the task picker, test and diagnostics actions in Zed.
vim.keymap.set("n", "<leader>mr", function()
  require("overseer").new_task({ cmd = { "mise", "run", "test" }, cwd = vim.fn.getcwd() }):start()
end, { desc = "Run mise test" })
vim.keymap.set("n", "<leader>md", function()
  vim.diagnostic.setqflist()
end, { desc = "Project diagnostics" })
