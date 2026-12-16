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
# Search in-memory history first to avoid launching Atuin for every keystroke.
ZSH_AUTOSUGGEST_STRATEGY=(history atuin)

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
