# Keep Graphviz's dot command available.
dots() {
  if [[ $1 == why && $2 == [a-zA-Z0-9_]* ]]; then whence -w -- "$2" || :; fi
  case ${1:-} in
    ''|help|-h|--help) mise -C "$HOME/.dotfiles" tasks ls --no-global ;;
    *) DOTS_CALLER=$PWD DOTS_CALLER_PATH=$PATH mise -C "$HOME/.dotfiles" run "$@" ;;
  esac
}

_dots() {
  if (( CURRENT == 2 )); then
    local -a tasks
    tasks=("$HOME"/.dotfiles/.mise/tasks/*(N-*:t))
    _describe 'dotfiles task' tasks
  else
    local -a flags=(--help)
    # Only read the selected task's header on Tab. Never source a task.
    local task=$words[2] directive flag rest
    local file=$HOME/.dotfiles/.mise/tasks/$task
    if [[ -n $task && $task != *[^a-zA-Z0-9_-]* && -f $file && -x $file ]]; then
      while IFS='"' read -r directive flag rest && [[ $directive == '#'* ]]; do
        [[ $directive == '#USAGE flag ' && $flag == --* ]] || continue
        flags+=("${flag%% *}")
      done < "$file"
    fi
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
  unsetopt xtrace
  unset OPENROUTER_API_KEY
  local key bin
  bin=$(mise -C "$HOME/.dotfiles" which fnox)
  key=$(/usr/bin/security find-generic-password -a "$(/usr/bin/id -un)" -s openrouter -w) || return 1
  [[ -n $key ]] || return 1
  # A pipe keeps the credential out of argv and files. Keep stdin available to the command.
  "$bin" --config <(
    print -r -- '[providers.login]'
    print -r -- 'type = "plain"'
    print -r -- '[secrets]'
    print -r -- 'OPENROUTER_API_KEY = { provider = "login", value = '$(print -rn -- "$key" | /usr/bin/jq -Rs .)' }'
  ) --no-daemon exec --redact -- "$@"
)
