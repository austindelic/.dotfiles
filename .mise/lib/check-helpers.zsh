#!/bin/zsh -f
set -e
ZDOTDIR=$PWD/zsh/config
fpath=($ZDOTDIR/.zfunctions $fpath)
autoload -Uz dev
source "$ZDOTDIR/.zshrc.d/helpers.zsh"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
export MISE_TRUSTED_CONFIG_PATHS="$tmp" MISE_AUTO_INSTALL=0
mkdir -p .mise/tasks
cat > .mise/tasks/probe <<'SH'
#!/bin/sh
printf '%s\n' "$1" "$2" > result
SH
chmod +x .mise/tasks/probe
FZF_DEFAULT_OPTS='--filter=probe' dev tasks 'a b' '$(false)'
[[ $(<result) == $'a b\n$(false)' ]]
print '{"valid":true}' |json |grep -q true
print text > 'a :$b'
big . >/dev/null
recent . >/dev/null
retry 2 true
if freeport 90000; then exit 1; fi
if retry 0 true; then exit 1; fi
# No host processes are queried or signalled.
ps() { if [[ -f identity ]]; then print replaced; else touch identity; print original; fi; }
kill() { touch signalled; }
if dev confirm-process 123 TERM <<< 123; then exit 1; fi
[[ ! -e signalled ]]
if (path=(); rehash; dev search foo); then exit 1; else [[ $? == 127 ]]; fi
echo 'helpers passed'
