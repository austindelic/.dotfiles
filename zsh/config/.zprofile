
# Added by OrbStack: command-line tools and integration
# This won't be added again if you remove it.
source ~/.orbstack/shell/init.zsh 2>/dev/null || :
# Interactive logins get full activation from .zshrc. Keep shims for login scripts.
if [[ ! -o interactive ]]; then
# >>> TNS managed setup >>>
eval "$('/opt/homebrew/bin/brew' shellenv)"
eval "$('/opt/homebrew/bin/mise' activate zsh --shims)"
# <<< TNS managed setup <<<
fi
