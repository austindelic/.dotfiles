#!/bin/zsh -ef
# Isolated, real public deployment and repeated locked installation.
set -o pipefail
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
root="$tmp/Fixture User"
mkdir -p "$root/.dotfiles"
git archive HEAD | tar -xf - -C "$root/.dotfiles"
py=$(whence -p python3)
clean() {
  env -i HOME="$root" USER=fixture LOGNAME=fixture PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin \
    GIT_CONFIG_NOSYSTEM=1 MISE_AUTO_INSTALL=0 MISE_TRUSTED_CONFIG_PATHS="$root" "$@"
}
cd "$root"
print '[user]\n  name = Fixture\n  email = fixture@example.invalid' > .gitconfig
for i in 1 2; do
  clean usage_apply=true "$py" -B .dotfiles/.mise/v2/setup.py >/dev/null
  if [[ ${DOTS_CI_BREW:-0} == 1 && ${RUNNER_ENVIRONMENT:-} == github-hosted ]]; then
    clean MISE_YES=1 mise bootstrap packages apply --manager brew
    for tool in atuin bat eza fd fzf gh git git-lfs nvim rg yazi zellij zoxide; do
      clean /bin/zsh -fc 'whence -p "$1" >/dev/null' zsh "$tool"
    done
  fi
  clean mise dot apply --yes
  clean mise install --locked python node uv
  clean mise dot status --json | jq -e 'all(.files[]; .state=="applied")' >/dev/null
  clean mise exec -- node --version
  clean mise exec -- python --version
  clean mise exec -- uv --version
  clean git config user.name | grep -qx Fixture
  shasum -a 256 .config/mise/{config.toml,mise.lock} > "$tmp/$i"
done
cmp "$tmp/1" "$tmp/2"
if clean /bin/zsh -fc 'whence -p nvim >/dev/null'; then
  clean usage_action=servers usage_profile=web,ai usage_apply=true "$py" -B .dotfiles/.mise/v2/tools.py editors >/dev/null
  clean usage_action=snippets usage_apply=true "$py" -B .dotfiles/.mise/v2/tools.py editors >/dev/null
  clean nvim --clean --headless -l .dotfiles/.mise/v2/editor-check.lua
fi
