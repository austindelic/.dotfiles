# Keep Graphviz's dot command available.
dots() {
  case ${1:-} in
    ''|help|-h|--help) mise -C "$HOME/.dotfiles" tasks ls --no-global ;;
    *) mise -C "$HOME/.dotfiles" run "$@" ;;
  esac
}
