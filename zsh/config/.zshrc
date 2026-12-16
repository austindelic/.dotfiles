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
_dots_bundle=$HOME/.local/share/dots/active
[[ -L $_dots_bundle ]] || _dots_bundle=$HOME/.local/share/dots/sheldon
_dots_bundle=${_dots_bundle:A}
_bundle=$_dots_bundle/init.zsh
if [[ -s $_bundle && $_bundle -nt $HOME/.dotfiles/zsh/plugins.toml ]] && source "$_bundle"; then
  _plugin_loader=sheldon
else
  unset _bundle _plugin_loader
  PROMPT='%~ %# '
  source "$ZDOTDIR/.zshrc.d/dots.zsh"
  print -u2 'Sheldon bundle missing, stale or incomplete. Run dots plugins --apply, then exec zsh -l.'
  return 0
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
  ZSH_COMPDUMP=$XDG_CACHE_HOME/zsh/zcompdump-$ZSH_VERSION-${_plugin_loader}-${_dots_bundle:t}
  # Keep the security audit and registration synchronous. On first use
  # bypass ez-compinit's touch, which would publish an empty cache before
  # the stock writer can rename its finished snapshot into place.
  if [[ ! -s $ZSH_COMPDUMP ||
        $ZDOTDIR/.zstyles -nt $ZSH_COMPDUMP ||
        $_dots_bundle/init.zsh -nt $ZSH_COMPDUMP ]]; then
    [[ -d $ZSH_COMPDUMP:h ]] || mkdir -p -m 700 "$ZSH_COMPDUMP:h"
    [[ ! -e $ZSH_COMPDUMP.zwc ]] || rm -f -- "$ZSH_COMPDUMP.zwc"
    () {
      local index=$_dots_bundle/comp-$ZSH_VERSION REPLY tmp
      [[ -s $index && -s $index.inputs &&
         $index -nt $index:h/init.zsh && $index -nt $ZDOTDIR/.zstyles ]] || return 1
      _dots_completion_inputs && [[ $REPLY == "$(<$index.inputs)" ]] || return 1
      tmp=$(mktemp "$ZSH_COMPDUMP.XXXXXX") || return 1
      # Run the normal permission and file-count checks before publication.
      if ! print -r -- "$(<$index)" >| "$tmp"; then
        rm -f -- "$tmp"
        return 1
      fi
      if ! compinit -i -d "$tmp"; then
        rm -f -- "$tmp"
        return 1
      fi
      _comp_dumpfile=$ZSH_COMPDUMP
      mv -f -- "$tmp" "$ZSH_COMPDUMP" || rm -f -- "$tmp"
      return 0
    } || {
      # A config change can leave the file count unchanged. Force a rescan.
      [[ ! -e $ZSH_COMPDUMP ]] || rm -f -- "$ZSH_COMPDUMP"
      compdump() {
        unfunction compdump
        autoload -RUz compdump
        ( compdump ) </dev/null >/dev/null 2>&1 &!
      }
      compinit -i -d "$ZSH_COMPDUMP"
    }
  else
    run-compinit
  fi
fi
# >>> TNS managed setup >>>
[[ $HOMEBREW_PREFIX == /opt/homebrew ]] || source "$ZDOTDIR/.brew.zsh"
eval "$('/opt/homebrew/bin/mise' activate zsh)"
# <<< TNS managed setup <<<
(( $+functions[compdef] )) && compdef _dots dots

# Defer Taskwarrior's database queries until this shell first uses it.
if [[ ${DOTS_TASK_PROMPT:-auto} == auto ]] && (( $+functions[p10k] )); then
  _dots_start_task_prompt() {
    setopt localoptions extendedglob
    [[ ${1##[[:space:]]#} == (task|td|taskwarrior-tui)(\ *|) ]] || return 0
    add-zsh-hook -d preexec _dots_start_task_prompt
    POWERLEVEL9K_RIGHT_PROMPT_ELEMENTS+=(taskwarrior)
    p10k reload
  }
  autoload -Uz add-zsh-hook
  add-zsh-hook preexec _dots_start_task_prompt
fi
