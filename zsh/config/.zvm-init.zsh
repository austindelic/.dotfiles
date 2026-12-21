# The pinned plugin forks for every widget lookup. Delegate existing bindings
# to its wrapper and register new names directly through ZLE.
zvm_before_init() {
  zmodload zsh/zleparameter || return
  # The repeat tracker returns false outside insert mode. A nonzero redraw
  # status stops add-zle-hook-widget before syntax highlighting can run.
  functions[_dots_zvm_redraw]=$functions[zvm_zle-line-pre-redraw]
  zvm_zle-line-pre-redraw() {
    _dots_zvm_redraw "$@"
    return 0
  }

  functions[_zvm_register_existing]=$functions[zvm_define_widget]
  zvm_define_widget() {
    if (( ${+widgets[$1]} )); then
      _zvm_register_existing "$@"
    else
      zle -N "$1" "${2:-$1}"
    fi
  }
}
