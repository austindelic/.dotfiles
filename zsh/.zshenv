export XDG_CONFIG_HOME=${XDG_CONFIG_HOME:-$HOME/.config}
export XDG_DATA_HOME=${XDG_DATA_HOME:-$HOME/.local/share}
export XDG_CACHE_HOME=${XDG_CACHE_HOME:-$HOME/.cache}

# Ensure path arrays do not contain duplicates.
typeset -gU PATH path FPATH fpath
export ZDOTDIR=$HOME/.dotfiles/zsh/config
path=(
  $HOME/{,s}bin(N)
  $HOME/.local/{,s}bin(N)
  /opt/{homebrew,local}/{,s}bin(N)
  /usr/local/{,s}bin(N)
  /Applications/Ghostty.app/Contents/MacOS(N)
  $path
)
