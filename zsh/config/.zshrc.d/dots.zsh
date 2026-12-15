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
      backup|clean|sync|update|upgrade|restore|weekly) flags+=(--apply) ;;
      skills) flags+=(--verify) ;;
    esac
    _values 'option' $flags
  fi
}
