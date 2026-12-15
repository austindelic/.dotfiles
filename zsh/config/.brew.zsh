# Generate only Homebrew's static Zsh setup. Never cache the caller's PATH.
() {
  local cache=$XDG_CACHE_HOME/zsh/brew.zsh tmp
  if [[ -s $cache && $cache -nt /opt/homebrew/bin/brew &&
        $cache -nt /opt/homebrew/Library/Homebrew/cmd/shellenv.sh &&
        $cache -nt $ZDOTDIR/.brew.zsh ]]; then
    source "$cache"
    return
  fi
  if mkdir -p -m 700 "${cache:h}" && tmp=$(mktemp "$cache.XXXXXX"); then
    if /usr/bin/env -i HOME="$HOME" USER="$USER" PATH=/usr/bin:/bin /opt/homebrew/bin/brew shellenv zsh > "$tmp" &&
       [[ -s $tmp ]] && mv -f "$tmp" "$cache"; then
      source "$cache"
      return
    fi
    rm -f -- "$tmp"
  fi
  eval "$(/opt/homebrew/bin/brew shellenv zsh)"
}
