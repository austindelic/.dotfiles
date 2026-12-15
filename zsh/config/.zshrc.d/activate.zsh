export PATH="/opt/homebrew/bin:$PATH"
export PATH="/opt/still/bin:$PATH"
export PATH="$HOME/.cargo/bin:$PATH"
export PATH="$HOME/.rustup/toolchains/stable-aarch64-apple-darwin/bin:$PATH"
export PATH="/opt/homebrew/opt/ccache/libexec:$PATH"
export HOMEBREW_NO_ENV_HINTS=1
# Cache only Homebrew-generated shell code. Atuin still creates a new session
# when the script is sourced. Rebuild after a brew upgrade or config edit.
_load_shell_init() {
  local tool=$1 bin=${commands[$1]} tmp
  [[ -n $bin ]] || return 1
  local cache=$XDG_CACHE_HOME/zsh/$tool-${bin:A:h:h:t}.zsh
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
export EDITOR="zed --wait"
export STU_ROOT_DIR="$HOME/.config/stu"
export GPG_TTY=$TTY
export VCPKG_ROOT=~/.vcpkg
export ANDROID_HOME="$HOME/Library/Android/sdk"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export PATH="$ANDROID_HOME/emulator:$ANDROID_HOME/platform-tools:$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
HISTFILE="${XDG_DATA_HOME:-$HOME/.local/share}/zsh/history"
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
