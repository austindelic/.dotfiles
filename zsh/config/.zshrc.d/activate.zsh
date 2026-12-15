export PATH="/opt/homebrew/bin:$PATH"
export PATH="/opt/still/bin:$PATH"
export PATH="$HOME/.cargo/bin:$PATH"
export PATH="$HOME/.rustup/toolchains/stable-aarch64-apple-darwin/bin:$PATH"
export PATH="/opt/homebrew/opt/ccache/libexec:$PATH"
export HOMEBREW_NO_ENV_HINTS=1
eval "$(zoxide init zsh)"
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
eval "$(atuin init zsh)"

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
