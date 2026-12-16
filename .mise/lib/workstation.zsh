failed=0
python3 .mise/lib/health.py locks || failed=1
if report=$(mise bootstrap status --missing --json); then
  jq -er '"\(.dotfiles.files | length) dotfile entries, \([.packages[].packages[]] | length) packages, \(.tools | length) tools in sync"' <<< "$report"
else
  print -u2 'Bootstrap drift or error. Run mise bootstrap status --missing for details.'
  failed=1
fi

assets=$(git lfs ls-files --json)
missing=$(jq -r '.files[] | select(.checkout == false) | .name' <<< "$assets")
for file in ${(f)missing}; do
  if [[ -f $file ]]; then
    print -u2 "Git LFS pointer in $file. Run git lfs pull."
    failed=1
  else
    print -u2 "Deleted locally, review before committing: $file"
  fi
done

for file in zsh/.zshenv zsh/config/{.zprofile,.zshrc,.zstyles,.p10k.zsh,.brew.zsh,.zvm-init.zsh,.zfunctions/*,.zshrc.d/*.zsh} .mise/lib/*.zsh .mise/tasks/*; do
  if ! /bin/zsh -fn "$file"; then
    print -u2 "Syntax check failed: $file"
    failed=1
  fi
done
.mise/tasks/skills || failed=1
for file in agents/AGENTS.md agents/CLAUDE.md agents/skills/*/SKILL.md; do
  if ! git ls-files --error-unmatch -- "$file" >/dev/null 2>&1; then
    print -u2 "Missing from a fresh clone: $file"
  fi
done
exit $failed
