#!/bin/zsh
#
# .aliases - Set whatever shell aliases you want.
#
yazi-wrapper() {
  local tmp cwd
  tmp=$(mktemp) || return
  {
    yazi "$@" --cwd-file="$tmp" || return
    cwd=$(<"$tmp")
    if [[ -n $cwd && $cwd != $PWD ]]; then builtin cd -- "$cwd"; fi
  } always {
    rm -f -- "$tmp"
  }
}

# Run the picker in its own directory so previews resolve relative paths.
_pick_directory() {
  local root=$1 label=$2 query=$3 selected
  shift 3
  [[ -d $root ]] || { print -u2 "Missing directory: $root"; return 1; }
  IFS= read -r -d '' selected < <(
    builtin cd -q -- "$root" || exit 1
    fd --type d --print0 --strip-cwd-prefix "$@" |
      fzf --read0 --print0 --height=50% --reverse --border --prompt="$label> " \
          --query="$query" --preview 'eza -1 --color=always --icons=always -- {}'
  ) || return 1
  builtin cd -- "$root/$selected"
}
cproj() { _pick_directory "$HOME/Projects" project "$*" --max-depth 1; }
wproj() { _pick_directory "$HOME/work" work "$*" --max-depth 1; }
cdf()   { _pick_directory "$PWD" directory "$*"; }

function fkill {   # fkill, or fkill KILL to force
  local pid
  pid=$(ps -axo pid,user,command | fzf --header-lines=1 --height 40% --reverse | awk '{print $1}') || return
  [[ -n $pid ]] && kill -"${1:-TERM}" "$pid"
}

function mkcd { mkdir -p -- "$1" && builtin cd -- "$1" }

function tools_menu() {
  local selection cmd action

  selection=$(
    cat <<'EOF' | fzf --height=40% --reverse --border --prompt='tool> '
fd         | fd – better find
rg         | ripgrep – fast grep
btop       | top – resource monitor
yazi       | yazi – TUI file manager
eza        | ls – modern ls
bat        | bat – cat with syntax highlighting
dust       | dust – disk usage
duf        | duf – disk free viewer
procs      | procs – modern ps
xh         | xh – HTTP client
doggo     | doggo – dig replacement
tokei      | tokei – code counter
taskwarrior-tui | td – task manager TUI
lazygit    | lg – git TUI
zellij     | zj – terminal multiplexer
y          | y – yazi wrapper (file manager + cd)
p          | p – project switcher (cproj)
fk         | fk – pick a process and kill
ghostty    | ghostty – launch Ghostty terminal
hyperfine  | bench - modern benchmarking tool
gping      | pingg - ping with a graph gui
EOF
  ) || return

  cmd=${selection%% *}

  echo "Selected: $selection"
  echo -n "[r]un, [t]ldr, [q]uit: "
  read -k1 action
  echo

  case "$action" in
    r|$'\n')
      case $cmd in
        y) yazi-wrapper ;;
        p) cproj ;;
        fk) fkill ;;
        fd|rg|btop|yazi|eza|bat|dust|duf|procs|xh|doggo|tokei|taskwarrior-tui|lazygit|zellij|ghostty|hyperfine|gping)
          command "$cmd" ;;
      esac ;;
    t)       tldr "$cmd" 2>/dev/null || echo "No tldr for $cmd" ;;
    *)       ;;  # quit/do nothing
  esac
}


function toggle_fps() {
  # Read current value (empty string if not set)
  local current
  current=$(/bin/launchctl getenv MTL_HUD_ENABLED 2>/dev/null)

  if [[ "$current" == "1" ]]; then
    echo "Disabling macOS Metal FPS HUD…"
    /bin/launchctl unsetenv MTL_HUD_ENABLED
    echo "Disabled. (Restart apps to apply)"
  else
    echo "Enabling macOS Metal FPS HUD…"
    /bin/launchctl setenv MTL_HUD_ENABLED 1
    echo "Enabled. (Restart apps to apply)"
  fi
}

function sourcecddf() {
  source ~/.config/zsh/.zshrc
}

# menus
alias tools='tools_menu'
alias help='tools'
alias p=project
alias wo='wproj'
#modern unix:
# alias cat='bat'
alias ls='eza --icons --group-directories-first'

#tools
alias pingg='gping'
alias bench='hyperfine'
alias fk='fkill'
alias g=git
alias vi=vim
alias b="brew"
alias lg='lazygit'
alias gg='lazygit'
alias cddf='cd ~/.dotfiles'
alias lua='luajit'
alias vim='nvim'
alias nvid='neovide'
alias ghostty='/Applications/Ghostty.app/Contents/MacOS/ghostty'
alias cloc='tokei'
alias td='taskwarrior-tui'
alias y='yazi-wrapper'
alias zj='zellij'
alias ghmd='gh markdown-preview'
alias calc='kalker'
alias lssh='lazyssh'
alias whisper='whisper-cli -m ~/models/whisper/ggml-large-v3-turbo-q5_0.bin'
# productivity
alias ou="ollama serve >/dev/null 2>&1 &" #ollama up
alias od='pkill ollama' #ollama down
alias c='clear'
alias h='history'
alias ..='cd ..'
alias ...='cd ../..'
alias ....='cd ../../..'
alias -- -='cd -'            # go back
alias ll='eza -lha --icons --group-directories-first'
alias lt='eza --tree --level=2 --icons'
alias ltt='eza --tree --level=4 --icons'
alias la='eza -a --icons'
alias ai='cursor'
alias nproc="sysctl -n hw.physicalcpu"
alias mr="mise run"
alias voxconvert="/Applications/vengi-voxconvert.app/Contents/MacOS/vengi-voxconvert"
alias vox2fbx='blender --background --python convert.py -- out128x.vox model.fbx'
alias ct='command codex'
codex() {
  open -a "ChatGPT" "${1:-.}"
}
# misc
