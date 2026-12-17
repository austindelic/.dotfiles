"""Defer the pinned fzf-git help subprocess until the help widget runs."""

import sys
from pathlib import Path

init = Path(sys.argv[1])
root = init.parent
source = root / "repos/github.com/junegunn/fzf-git.sh/fzf-git.sh"
target = root / "fzf-git.sh/fzf-git.sh"
code = source.read_text()
line = """eval "fzf-git-$o-widget() { zle -M '$(_fzf_git_list_bindings)' }" """
line = line.rstrip()
widget = """eval "fzf-git-$o-widget"'() { zle -M "$(_fzf_git_list_bindings)" }'"""
load = f'source "{source}"'
script = init.read_text()
if code.count(line) != 1 or script.count(load) != 1:
    sys.exit("Review changed fzf-git help binding before rebuilding")
target.parent.mkdir()
target.write_text(code.replace(line, widget))
init.write_text(script.replace(load, f'source "{target}"'))
