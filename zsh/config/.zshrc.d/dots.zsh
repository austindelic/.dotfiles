# Keep Graphviz's dot command available.
dots() {
  case ${1:-} in
    ''|help|-h|--help) mise -C "$HOME/.dotfiles" tasks ls --no-global ;;
    *) mise -C "$HOME/.dotfiles" run "$@" ;;
  esac
}

_dots() {
  if (( CURRENT == 2 )); then
    local -a tasks
    tasks=("$HOME"/.dotfiles/.mise/tasks/*(N-*:t))
    _describe 'dotfiles task' tasks
  else
    local -a flags=(--help)
    case $words[2] in
      backup|clean|sync|update|upgrade|restore|weekly|report|plugins) flags+=(--apply) ;;
      bench) flags+=(--baseline --runs --cold) ;;
      skills) flags+=(--verify) ;;
    esac
    _values 'option' $flags
  fi
}

# Reuse the Keychain service used by claude-or. Never write a key to disk.
with-openrouter() (
  emulate -L zsh
  setopt err_exit
  if (( ! $# )); then
    print -u2 'Usage: with-openrouter command [args...]'
    return 2
  fi
  local bin account config
  bin=$(mise -C "$HOME/.dotfiles" which fnox)
  account=$(id -un)
  [[ $account != *[^a-zA-Z0-9._-]* ]] || return 1
  config=$(mktemp -d)
  trap 'rm -f -- "$config/fnox.toml"; rmdir "$config"' EXIT
  cat > "$config/fnox.toml" <<TOML
[providers.login]
type = "keychain"
service = "openrouter"

[secrets]
OPENROUTER_API_KEY = { provider = "login", value = "$account", if_missing = "error" }
TOML
  unset OPENROUTER_API_KEY
  "$bin" --config "$config/fnox.toml" --no-daemon exec --redact -- "$@"
)
