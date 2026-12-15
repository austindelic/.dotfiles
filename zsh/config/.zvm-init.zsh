# The pinned plugin forks for every widget lookup. Delegate existing bindings
# to its wrapper and register new names directly through ZLE.
zvm_before_init() {
  zmodload zsh/zleparameter || return
  functions[_zvm_register_existing]=$functions[zvm_define_widget]
  zvm_define_widget() {
    if (( ${+widgets[$1]} )); then
      _zvm_register_existing "$@"
    else
      zle -N "$1" "${2:-$1}"
    fi
  }
}
