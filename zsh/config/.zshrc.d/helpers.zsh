ports()      { dev ports "$@"; }
freeport()   { dev freeport "$@"; }
logs()       { dev logs "$@"; }
envdiff()    { dev envdiff "$@"; }
pathdoctor() { dev pathdoctor "$@"; }
scratch()    { dev scratch "$@"; }
serve()      { dev serve "$@"; }
retry()      { dev retry "$@"; }
notify()     { dev notify "$@"; }
big()        { dev big "$@"; }
recent()     { dev recent "$@"; }
copypath()   { dev copypath "$@"; }
json()       { dev json "$@"; }
snippets()   { dev snippets "$@"; }
abbr()       { dev snippets list; }
_expand_abbreviation() { dev snippets expand; }
zle -N _expand_abbreviation
bindkey -M viins '^X ' _expand_abbreviation

# Opt in with a positive threshold. Keep the command and arguments private.
if [[ $ZSH_NOTIFY_SECONDS == <1-> && -z $SSH_CONNECTION && ( $TERM_PROGRAM != ghostty || -n $ZELLIJ ) ]]; then
  autoload -Uz add-zsh-hook
  _notify_start() { typeset -g _notify_since=$SECONDS; }
  _notify_finish() {
    local result=$?
    if [[ -n $_notify_since ]] && (( SECONDS - _notify_since >= ZSH_NOTIFY_SECONDS )); then
      notify "Finished in $((SECONDS - _notify_since))s (exit $result)" &!
    fi
    unset _notify_since
  }
  add-zsh-hook preexec _notify_start
  add-zsh-hook precmd _notify_finish
fi
