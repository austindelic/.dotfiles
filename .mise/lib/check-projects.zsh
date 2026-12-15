#!/bin/zsh -f
set -e
ZDOTDIR=$PWD/zsh/config
fpath=($PWD/zsh/config/.zfunctions $fpath)
autoload -Uz project
tmp=$(mktemp -d)
tmp=${tmp:A}
trap 'rm -rf -- "$tmp"' EXIT
export PROJECTS_HOME="$tmp/Projects" WORK_HOME="$tmp/work" XDG_CACHE_HOME="$tmp/cache"
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=test GIT_AUTHOR_EMAIL=test@example.invalid GIT_COMMITTER_NAME=test GIT_COMMITTER_EMAIL=test@example.invalid
mkdir "$WORK_HOME"
project new 'a $project'
git init -q -b main
git commit -qm start --allow-empty
project branch new feature
FZF_DEFAULT_OPTS='--filter=main' project branch
project worktree new test "$tmp/work/another dir"
[[ $PWD == "$tmp/work/another dir" ]]
FZF_DEFAULT_OPTS='--filter=project' project worktree
[[ $PWD == "$PROJECTS_HOME/a \$project" ]]
touch changed
project refresh
project summary
cd "$tmp"
FZF_DEFAULT_OPTS='--filter=project' project dirty
[[ $PWD == "$PROJECTS_HOME/a \$project" ]]
project clone "$PWD" 'local clone'
[[ $PWD == "$PROJECTS_HOME/local clone" ]]
FZF_DEFAULT_OPTS='--filter=project' project
[[ $PWD == "$PROJECTS_HOME/a \$project" ]]
echo 'projects passed'
