[[ -z ${_dots_fzf_loaded:-} ]] || return 0
typeset -g _dots_fzf_loaded=1
# Completion styles for fzf-tab. The completion preset sets menu styles that it can't work with.
zstyle ':completion:*' menu no
zstyle -d ':completion:*:*:*:*:*' menu
zstyle -d ':completion:*:*:cd:*:directory-stack' menu
zstyle -d ':completion:*:*:kill:*' menu
zstyle -d ':completion:*:man:*' menu
zstyle ':completion:*:descriptions' format '[%d]'
zstyle ':completion:*:git-checkout:*' sort false
zstyle ':fzf-tab:*' switch-group '<' '>'
zstyle ':fzf-tab:complete:(cd|z|__zoxide_z):*' fzf-preview 'eza -1 --color=always --icons=always $realpath'

# Ctrl-T finds files, left Option-C changes directory. Ctrl-R stays with atuin.
export FZF_CTRL_T_OPTS="--walker-skip .git,node_modules,target --preview 'bat -n --color=always {}'"
export FZF_ALT_C_OPTS="--walker-skip .git,node_modules,target --preview 'eza --tree --level=2 --color=always {}'"
if [[ -o zle ]]; then
  # Only load widgets. fzf-tab already owns completion.
  if [[ -r /opt/homebrew/opt/fzf/shell/key-bindings.zsh ]]; then
    FZF_CTRL_R_COMMAND= source /opt/homebrew/opt/fzf/shell/key-bindings.zsh
  else
    FZF_CTRL_R_COMMAND= source <(fzf --zsh)
    enable-fzf-tab
  fi
fi

# Ctrl-X Ctrl-E edits the current command in $EDITOR.
autoload -Uz edit-command-line; zle -N edit-command-line
bindkey -M viins '^X^E' edit-command-line
bindkey -M vicmd '^X^E' edit-command-line

# Ctrl-Space can be reserved by macOS. Ctrl-X Ctrl-P also works in vi command mode.
for _action _key in palette '^X^P' projects '^[p' search '^[f' root '^[g' \
                    tasks '^[m' yazi '^[y' ports '^[o' snippets '^[s' worktree '^[w'; do
  zle -N "shell-$_action" _shell_action
  bindkey -M viins "$_key" "shell-$_action"
done
unset _action _key
bindkey -M vicmd '^X^P' shell-palette
bindkey -M viins '^[e' edit-command-line
bindkey -M viins '^[.' insert-last-word
bindkey -M viins '^ ' autosuggest-accept
# zsh-autosuggestions wraps forward-word for partial acceptance.
bindkey -M viins '^[[1;3C' forward-word

# The async worker waits for a PID handshake even when the buffer is ready.
# Show the edit before starting the worker, including on a busy machine.
if [[ $_plugin_loader == sheldon ]] && (( $+functions[_zsh_autosuggest_async_request] )); then
  functions[_dots_suggest_request]=$functions[_zsh_autosuggest_async_request]
  _zsh_autosuggest_async_request() {
    zle -R
    _dots_suggest_request "$@"
  }
fi

# Complete one plain directory directly. Keep quoting, options, fuzzy matches
# and ambiguous prefixes in fzf-tab's normal completion context.
_dots_tab() {
  local word=${LBUFFER##* } prefix
  local -a matches
  local -a argv=("${(z)LBUFFER}")
  if [[ $argv[1] == (:|cd|ls|eza|cat|bat|zed|nvim|open|cp|mv|mkdir|rmdir|du|pushd) &&
        -z $RBUFFER && $LBUFFER == *' '* && $word == ('~/'|/|./|../)* &&
        $word != */ && $LBUFFER != *[^a-zA-Z0-9_./~+:' '-]* ]]; then
    prefix=${word/#\~\//$HOME/}
    matches=("$prefix"*(NY2))
    if (( $#matches == 1 )) && [[ -d $matches[1] && ${matches[1]:t} != *[^a-zA-Z0-9_.+-]* ]]; then
      LBUFFER+=${matches[1]#"$prefix"}/
      POSTDISPLAY=
      return 0
    fi
  fi
  zle _dots_fuzzy_tab
}
zle -A fzf-tab-complete _dots_fuzzy_tab
zle -N fzf-tab-complete _dots_tab
