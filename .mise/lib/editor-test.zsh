#!/bin/zsh -ef
repo=$PWD
export NVIM_MASON_BIN="$lock:h/mason/bin" MISE_TRUSTED_CONFIG_PATHS=$tmp
project="$tmp/editor fixture"
cp -R .mise/editor "$project"
cd -q "$project"
mise run check
dirty_samples() {
  print 'const answer:number=6*7;console.log(answer);' > main.ts
  print 'local answer=6*7;print(answer)' > main.lua
  print 'fn main(){let answer=6*7;println!("{answer}");}' > main.rs
}
check_samples() {
  local ext
  for ext in lua rs ts; do cmp "main.$ext" "$repo/.mise/editor/main.$ext"; done
}
dirty_samples
for name in test format; do
  jq -e --arg name "mise $name" 'any(.[]; .label==$name and .cwd=="$ZED_WORKTREE_ROOT" and .command=="mise" and .args==["run",($name|split(" ")[1])])' "$repo/zed/tasks.json" >/dev/null
  mise run "$name"
done
check_samples
dirty_samples
export DOTS_PARITY_SCRIPT="$repo/.mise/lib/editor-test.lua"
nvim --headless -i NONE -n "+lua dofile(vim.env.DOTS_PARITY_SCRIPT)" +qa
check_samples
print 'b 2\ncontinue\np answer\ncontinue' | python3 -m pdb main.py > pdb.log
grep -q 'main.py(2)' pdb.log
mise run build
lldb --batch -o 'breakpoint set -f main.rs -l 3' -o run -o 'frame variable answer' ./sample > lldb.log
grep -q 'answer = 42' lldb.log
node <<'JS'
const inspector = require('node:inspector');
const session = new inspector.Session();
session.connect();
let hit = false;
session.on('Debugger.paused', message => {
  hit = message.params.callFrames[0].location.lineNumber === 1;
  session.post('Debugger.resume');
});
session.post('Debugger.enable');
session.post('Debugger.setBreakpointByUrl', {urlRegex: '/main\\.js$', lineNumber: 1});
require('./main.js');
session.disconnect();
if (!hit) process.exit(1);
JS
print 'Editor tasks, formatting and three debugger breakpoints passed'
