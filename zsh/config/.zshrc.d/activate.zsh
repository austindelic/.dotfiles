path=($HOME/.cargo/bin(N-/) /opt/still/bin(N-/) /opt/homebrew/bin(N-/) $path)
export HOMEBREW_NO_ENV_HINTS=1

# LLVM names these commands clang and clang++, rather than cc and c++.
alias cc='"${CC:-clang}"'
alias c++='"${CXX:-clang++}"'
# Cache only Homebrew-generated shell code. Atuin still creates a new session
# when the script is sourced. Rebuild after a brew upgrade or config edit.
_load_shell_init() {
  local tool=$1 bin=${commands[$1]} tmp
  [[ -n $bin ]] || return 1
  local cache=$XDG_CACHE_HOME/zsh/$tool-${bin:A:h:h:t}.zsh
  if [[ $tool == zoxide && -n $_ZO_RESOLVE_SYMLINKS ]]; then cache=${cache:r}-physical.zsh; fi
  if [[ $bin == /opt/homebrew/bin/* ]]; then
    if [[ -s $cache && $cache -nt $bin && $cache -nt $ZDOTDIR/.zshrc.d/activate.zsh &&
          ! $XDG_CONFIG_HOME/$tool/config.toml -nt $cache ]]; then
      source "$cache"
      return
    fi
    if mkdir -p -m 700 "${cache:h}" && tmp=$(mktemp "$cache.XXXXXX"); then
      if "$bin" init zsh > "$tmp" && [[ -s $tmp ]] && mv -f "$tmp" "$cache"; then
        source "$cache"
        return
      fi
      rm -f -- "$tmp"
    fi
  fi
  eval "$("$bin" init zsh)"
}
_load_shell_init zoxide
# Record logical paths without waiting for a subprocess on each cd. Leave
# zoxide's physical path mode and nonstandard initializers alone.
if [[ $functions[__zoxide_pwd] == *'pwd -L'* && $functions[__zoxide_hook] == *'zoxide add --'* ]]; then
  __zoxide_hook() { command zoxide add -- "$PWD" </dev/null >/dev/null &! }
fi
export EDITOR="zed --wait"
export STU_ROOT_DIR="$HOME/.config/stu"
export GPG_TTY=$TTY
export VCPKG_ROOT=~/.vcpkg
export ANDROID_HOME="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
path=("$ANDROID_HOME"/{emulator,platform-tools,cmdline-tools/latest/bin}(N-/) $path)
HISTFILE="${XDG_DATA_HOME:-$HOME/.local/share}/zsh/history"
[[ -d $HISTFILE:h ]] || mkdir -p -m 700 "$HISTFILE:h"
HISTSIZE=120000
SAVEHIST=100000
setopt HIST_IGNORE_SPACE HIST_REDUCE_BLANKS HIST_FCNTL_LOCK
# Atuin retains an existing session for this shell level. Let its own
# initializer handle missing entropy, other installations or other versions.
if [[ ${commands[atuin]:A} == /opt/homebrew/Cellar/atuin/18.*/bin/atuin &&
      ( -z $ATUIN_SESSION || $ATUIN_SHLVL != $SHLVL ) ]]; then
  _dots_atuin_session || :
fi
_load_shell_init atuin
# Atuin 18 backgrounds history end inside a second, synchronous subshell.
# Disown the same command directly. Leave other hook versions untouched.
() {
  local end='atuin history end --hook --exit $EXIT ${duration:+--duration=$duration} -- $ATUIN_HISTORY_ID > /dev/null 2>&1'
  local wrapper=$'(\n\t\t'"$end"$' &\n\t)'
  if [[ $functions[_atuin_precmd] == *"$wrapper"* ]]; then
    functions[_atuin_precmd]=${functions[_atuin_precmd]/"$wrapper"/"$end &!"}
  fi
}
unfunction _load_shell_init
# The async suggestion worker checks this directory before global history.
# Keep the query out of process arguments, as in Atuin's own strategy.
_zsh_autosuggest_strategy_directory() {
  suggestion=$(ATUIN_QUERY="$1" atuin search --filter-mode directory --search-mode prefix \
    --cmd-only --author '$all-user' --limit 1 2>/dev/null)
  [[ $suggestion != "$1" ]] || suggestion=
}
ZSH_AUTOSUGGEST_STRATEGY=(directory history atuin)

# Atuin updates LBUFFER after its redraw; redraw again so syntax highlighting runs.
if (( $+functions[_atuin_search] && ! $+functions[_atuin_search_without_final_redraw] )); then
  functions[_atuin_search_without_final_redraw]=$functions[_atuin_search]
  _atuin_search() {
    _atuin_search_without_final_redraw "$@"
    local ret=$?
    zle reset-prompt
    return $ret
  }
fi
bindkey -M vicmd '^R' atuin-search-vicmd

# Claude Code through OpenRouter, for this one process. Plain `claude` uses claude.ai.
claude-or() {
  local key
  key="$(security find-generic-password -a "$USER" -s openrouter -w)" || return
  ANTHROPIC_BASE_URL='https://openrouter.ai/api' \
  ANTHROPIC_AUTH_TOKEN="$key" \
  ANTHROPIC_API_KEY='' \
    command claude "$@"
}

# mise chains to this handler when it cannot resolve a command. Only suggest
# names, never run the correction or pass command arguments to the matcher.
if (( ! $+functions[command_not_found_handler] )); then
  command_not_found_handler() {
    print -ru2 -- "zsh: command not found: $1"
    if [[ $1 != *[^a-zA-Z0-9_.+-]* && $#1 -ge 3 && -n $commands[python3] ]]; then
      hash -f
      print -rl -- ${(k)commands} ${(k)aliases} ${(k)builtins} ${(k)functions} |
        command python3 -ISc '
import difflib, sys
word = sys.argv[1]
names = {s for s in sys.stdin.read().splitlines() if s.isprintable()}
swaps = [word[:i] + word[i:i+2][::-1] + word[i+2:] for i in range(len(word)-1)]
matches = [s for s in swaps if s in names] or difflib.get_close_matches(word, names, cutoff=0.8)
if matches:
    print("Did you mean " + " or ".join(matches) + "?", file=sys.stderr)
' "$1"
    fi
    return 127
  }
fi
