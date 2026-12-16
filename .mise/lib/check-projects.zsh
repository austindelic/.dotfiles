#!/bin/zsh -f
set -e
ZDOTDIR=$PWD/zsh/config
fpath=($PWD/zsh/config/.zfunctions $fpath)
autoload -Uz project
tmp=$(mktemp -d)
tmp=${tmp:A}
export MISE_TRUSTED_CONFIG_PATHS="$tmp" MISE_AUTO_INSTALL=0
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
print '[env]\nPORT = 3456' > mise.toml
touch changed
project refresh
project summary --cached | grep -q 'no upstream'
[[ -z $(project archive) ]]
git switch -q --detach
project summary | grep -q detached
git switch -q main
project summary --cached | grep -q 'Declared PORT 3456'
cd "$tmp"
FZF_DEFAULT_OPTS='--filter=project' project dirty
[[ $PWD == "$PROJECTS_HOME/a \$project" ]]
project clone "$PWD" 'local clone'
[[ $PWD == "$PROJECTS_HOME/local clone" ]]
FZF_DEFAULT_OPTS='--filter=project' project
[[ $PWD == "$PROJECTS_HOME/a \$project" ]]
git init --bare -q "$tmp/origin"
git remote add origin "$tmp/origin"
git push -qu origin main
project summary | grep -q '0 ahead 0 behind'
git clone -qb main "$tmp/origin" "$tmp/second"
git -C "$tmp/second" commit -q --allow-empty -m other
git -C "$tmp/second" push -q origin main
git commit -q --allow-empty -m local
git fetch -q
project refresh --full
project summary --cached | grep -q '1 ahead 1 behind'
[[ -z $(project archive) ]]
mkdir -p "$tmp/bin"
cat > "$tmp/bin/gh" <<'MOCK'
#!/bin/sh
printf '%s\n' '[{"number":1,"headRefName":"main","reviewDecision":"APPROVED","isDraft":false}]'
MOCK
chmod +x "$tmp/bin/gh"
PATH="$tmp/bin:$PATH" project reviews | grep -Fq '* 1 main APPROVED'
print '#!/bin/sh\nexit 1' > "$tmp/bin/gh"
if PATH="$tmp/bin:$PATH" project reviews 2>/dev/null; then exit 1; fi
echo 'projects passed'
