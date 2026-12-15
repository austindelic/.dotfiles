# Shift+Left/Right step through visited directories, Shift+Up goes to the parent.
# Whatever is typed on the line stays put. Adapted from zsh4humans.
setopt auto_pushd pushd_ignore_dups
DIRSTACKSIZE=100
my-redraw-prompt() {
  local f
  for f in chpwd $chpwd_functions precmd $precmd_functions; do
    (( $+functions[$f] )) && $f &>/dev/null
  done
  zle reset-prompt; zle -R
}
my-cd-rotate() {
  () {
    while (( $#dirstack )) && ! pushd -q $1 &>/dev/null; do popd -q $1; done
    (( $#dirstack ))
  } "$@" && my-redraw-prompt
}
my-cd-back()    { my-cd-rotate +1 }
my-cd-forward() { my-cd-rotate -0 }
my-cd-up()      { builtin cd -q .. && my-redraw-prompt }
zle -N my-cd-back; zle -N my-cd-forward; zle -N my-cd-up
bindkey -M viins '^[[1;2D' my-cd-back
bindkey -M viins '^[[1;2C' my-cd-forward
bindkey -M viins '^[[1;2A' my-cd-up
