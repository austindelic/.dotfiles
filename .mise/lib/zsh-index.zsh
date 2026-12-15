# Invoked by dots plugins with a clean environment and no user startup files.
typeset -gU path fpath
fpath=("$ZDOTDIR/.zfunctions" /opt/homebrew/share/zsh/site-functions $fpath)
autoload -Uz "$ZDOTDIR"/.zfunctions/*(N.:t)
source "$ZDOTDIR/.zstyles"
source "$1" || exit 1
_dots_completion_inputs || exit 1
print -r -- "$REPLY" > "$2.inputs" || exit 1
compinit -i -d "$2"
[[ -s $2 && ${_comps[git]} == _git && -n ${_comps[cd]} ]] || exit 1
