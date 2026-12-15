# Enable Powerlevel10k instant prompt. Should stay close to the top of .zshrc.
# Initialization code that may require console input (password prompts, [y/n]
# confirmations, etc.) must go above this block; everything else may go below.
if [[ -r "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh" ]]; then
  source "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh"
fi

# Load personal functions and Homebrew completions before plugins.
fpath=("$ZDOTDIR/.zfunctions" /opt/homebrew/share/zsh/site-functions $fpath)
autoload -Uz "$ZDOTDIR"/.zfunctions/*(N.:t)
source "$ZDOTDIR/.zstyles"
_bundle=$HOME/.local/share/dots/sheldon/init.zsh
if [[ ${ZSH_PLUGIN_MANAGER:-sheldon} == sheldon && -s $_bundle &&
      $_bundle -nt $HOME/.dotfiles/zsh/plugins.toml ]] && source "$_bundle"; then
    _plugin_loader=sheldon
else
    _plugin_loader=antidote
    source /opt/homebrew/opt/antidote/share/antidote/antidote.zsh
    antidote load
fi
unset _bundle

for _rc in "$ZDOTDIR"/.zshrc.d/*.zsh(N); do
  [[ ${_rc:t} == '~'* ]] || source "$_rc"
done
unset _rc

# To customize prompt, run `p10k configure` or edit .p10k.zsh.
[[ ! -f ${ZDOTDIR:-$HOME}/.p10k.zsh ]] || source ${ZDOTDIR:-$HOME}/.p10k.zsh
# Build completions once, cached. Remove the zcompdump cache and restart to force a refresh.
if (( $+functions[run-compinit] )); then
  ZSH_COMPDUMP=$XDG_CACHE_HOME/zsh/zcompdump-$ZSH_VERSION-${_plugin_loader}
  # Keep the security audit and registration synchronous. On first use
  # bypass ez-compinit's touch, which would publish an empty cache before
  # the stock writer can rename its finished snapshot into place.
  if [[ ! -s $ZSH_COMPDUMP ]]; then
    compdump() {
      unfunction compdump
      autoload -RUz compdump
      ( compdump ) </dev/null >/dev/null 2>&1 &!
    }
    [[ -d $ZSH_COMPDUMP:h ]] || mkdir -p -m 700 "$ZSH_COMPDUMP:h"
    compinit -i -d "$ZSH_COMPDUMP"
  elif [[ $ZDOTDIR/.zsh_plugins.txt -nt $ZSH_COMPDUMP || $ZDOTDIR/.zstyles -nt $ZSH_COMPDUMP ||
        $HOME/.local/share/dots/sheldon/init.zsh -nt $ZSH_COMPDUMP ]]; then
    run-compinit -f
  else
    run-compinit
  fi
fi
# >>> TNS managed setup >>>
[[ $HOMEBREW_PREFIX == /opt/homebrew ]] || eval "$('/opt/homebrew/bin/brew' shellenv)"
eval "$('/opt/homebrew/bin/mise' activate zsh)"
# <<< TNS managed setup <<<
(( $+functions[compdef] )) && compdef _dots dots
