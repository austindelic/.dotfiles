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

# Left Option-P switches projects and restores the current line at the next prompt.
_project_widget() {
  if cproj; then
    zle push-line
    zle accept-line
  else
    zle redisplay
  fi
}
zle -N _project_widget
bindkey -M viins '^[p' _project_widget
bindkey -M viins '^ ' autosuggest-accept
