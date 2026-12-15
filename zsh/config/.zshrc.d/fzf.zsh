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
  FZF_CTRL_R_COMMAND= source <(fzf --zsh)
  enable-fzf-tab   # fzf takes Tab, so hand it back
fi

# Ctrl-X Ctrl-E edits the current command in $EDITOR.
autoload -Uz edit-command-line; zle -N edit-command-line
bindkey -M viins '^X^E' edit-command-line
bindkey -M vicmd '^X^E' edit-command-line
