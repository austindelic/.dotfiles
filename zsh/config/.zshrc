#!/bin/zsh
#
# .zshrc - Zsh file loaded on interactive shell sessions.
#
# Enable Powerlevel10k instant prompt. Should stay close to the top of .zshrc.
# Initialization code that may require console input (password prompts, [y/n]
# confirmations, etc.) must go above this block; everything else may go below.
if [[ -r "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh" ]]; then
  source "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh"
fi

# Lazy-load (autoload) Zsh function files from a directory.
ZFUNCDIR=${ZDOTDIR:-$HOME}/.zfunctions
fpath=($ZFUNCDIR $fpath)
autoload -Uz $ZFUNCDIR/*(.:t)

# Set any zstyles you might use for configuration.
[[ ! -f ${ZDOTDIR:-$HOME}/.zstyles ]] || source ${ZDOTDIR:-$HOME}/.zstyles

# edit to what system you are using
fpath=(/opt/homebrew/share/zsh/site-functions $ZFUNCDIR $fpath)

# Create an amazing Zsh config using antidote plugins.
#
source /opt/homebrew/opt/antidote/share/antidote/antidote.zsh
# source $(brew --prefix antidote)/share/antidote/antidote.zsh
antidote load

# Source anything in .zshrc.d.
for _rc in ${ZDOTDIR:-$HOME}/.zshrc.d/*.zsh; do
  # Ignore tilde files.
  if [[ $_rc:t != '~'* ]]; then
    source "$_rc"
  fi
done
unset _rc

# To customize prompt, run `p10k configure` or edit .p10k.zsh.
[[ ! -f ${ZDOTDIR:-$HOME}/.p10k.zsh ]] || source ${ZDOTDIR:-$HOME}/.p10k.zsh
# Build completions once, cached. Run `run-compinit -f` to refresh after installing a tool.
(( $+functions[run-compinit] )) && run-compinit
# >>> TNS managed setup >>>
eval "$('/opt/homebrew/bin/brew' shellenv)"
eval "$('/opt/homebrew/bin/mise' activate zsh)"
# <<< TNS managed setup <<<
(( $+functions[compdef] )) && compdef _dots dots
