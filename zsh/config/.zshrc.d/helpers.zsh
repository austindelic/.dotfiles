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
if [[ $ZSH_NOTIFY_SECONDS == <1-> && -z $SSH_CONNECTION$SSH_TTY$GHOSTTY_RESOURCES_DIR && ${(L)TERM_PROGRAM} != ghostty ]]; then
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

# Keep terminal-managed titles by default. Never include the command or hostname.
if [[ $DOTS_PROJECT_TITLE == 1 && -t 1 ]]; then
  autoload -Uz add-zsh-hook
  _dots_project_title() {
    local label=${PWD:t} remote=''
    [[ -z $SSH_CONNECTION ]] || remote='SSH · '
    [[ $PWD != $HOME ]] || label='~'
    label=${label//[^[:alnum:]_.~ -]/_}
    printf '\e]2;%s%s\a' "$remote" "${label[1,50]}"
  }
  add-zsh-hook chpwd _dots_project_title
  _dots_project_title
fi
