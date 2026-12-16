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
retry 1 --timeout 5 /usr/bin/printf '%s' 'a b $(false)' > arg
[[ $(<arg) == 'a b $(false)' ]]
if retry 1 --timeout 1 /bin/sleep 5; then exit 1; else [[ $? == 124 ]]; fi
if freeport 90000; then exit 1; fi
if retry 0 true; then exit 1; fi
# No host processes are queried or signalled.
ps() { if [[ -f identity ]]; then print replaced; else touch identity; print original; fi; }
kill() { touch signalled; }
if dev confirm-process 123 TERM <<< 123; then exit 1; fi
[[ ! -e signalled ]]
if (path=(); rehash; dev search foo); then exit 1; else [[ $? == 127 ]]; fi
# An in-place rename must invalidate the precomputed completion inventory.
(
  autoload -Uz +X _dots_completion_inputs
  mkdir 'test functions'
  fpath=("$tmp/test functions")
  touch "$fpath[1]/_first"
  _dots_completion_inputs
  old=$REPLY
  mv "$fpath[1]/_first" "$fpath[1]/_other"
  _dots_completion_inputs
  [[ $REPLY != "$old" ]]
)
(
  autoload -Uz _dots_atuin_session
  _dots_atuin_session
  old=$ATUIN_SESSION
  _dots_atuin_session
  [[ $ATUIN_SESSION != "$old" && $#ATUIN_SESSION == 32 && $ATUIN_SESSION[13] == 7 && $ATUIN_SESSION[17] == [89ab] ]]
  sysread() { return 1; }
  old=$ATUIN_SESSION
  if _dots_atuin_session 2>/dev/null; then exit 1; fi
  [[ $old == "$ATUIN_SESSION" ]]
)
(
  autoload -Uz workspace
  mkdir 'project dir'
  zed() { [[ $1 == "$PWD" ]]; }
  zellij() { [[ $1 == --layout-string ]] && print -r -- "$2" > "$tmp/layout"; }
  workspace --preview "project dir" | grep -q "project dir"
  [[ ! -e $tmp/layout ]]
  workspace 'project dir'
  grep -Fq 'project dir"' "$tmp/layout"
  grep -Fq 'split_direction="vertical"' "$tmp/layout"
  workspace "$tmp" probe
  grep -Fq 'args "run" "probe"' "$tmp/layout"
  if workspace . --invalid; then exit 1; fi
)
for context in local ghostty nested ssh; do
  (
    unset SSH_CONNECTION SSH_TTY GHOSTTY_RESOURCES_DIR ZELLIJ TERM_PROGRAM
    unfunction _notify_finish 2>/dev/null || true
    ZSH_NOTIFY_SECONDS=5
    case $context in
      local) ZELLIJ=1 ;;
      ghostty) TERM_PROGRAM=Ghostty ;;
      nested) GHOSTTY_RESOURCES_DIR=fixture ZELLIJ=1 ;;
      ssh) SSH_CONNECTION=fixture ;;
    esac
    source "$ZDOTDIR/.zshrc.d/helpers.zsh"
    if [[ $context == local ]]; then (( $+functions[_notify_finish] ))
    else (( ! $+functions[_notify_finish] )); fi
  )
done
echo 'helpers passed'
