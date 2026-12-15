# Global Codex workflow

## Workflow routing

- Keep changes minimal. Reuse existing code, standard-library features,
  platform capabilities and installed dependencies before adding abstractions.

- For trivial, low-risk edits, keep the workflow lightweight.

## Tools and logins

- Many tools are installed through mise. Before concluding a command is
  unavailable, check `mise ls -i` for an installed version.
- Run active tools with `mise exec -- <command>`. If a tool is installed but
  inactive in the current directory, use
  `mise exec <tool>@<installed-version> -- <command>`.
- Run relevant login and authentication commands through mise so they use the
  expected executable and environment. Do not print credentials or secret
  environment values while diagnosing access.

## Browser verification

- For user-facing web changes, use the Playwright CLI skill to test the actual
  affected flow before completion.
- Check relevant console errors, failed network requests and expected UI state.
- Do not launch browser automation for backend-only or non-web tasks.

## Git and pull requests

- Commit task-related changes after coherent milestones and before handoff.
  Stage only files for the current task; keep unrelated changes out of commits.
- For completed repository work ready for review, normally push a feature
  branch and open a pull request to `dev`. Use judgment for small or local-only
  tasks, and follow explicit user instructions.
- Promotion follows the repository's release process from `dev` to `staging`
  to `main`. Ordinary feature work does not open promotion pull requests.
- If `dev` or `staging` is absent, follow the repository's existing branch
  policy. Do not create missing branches automatically.
- Opening a pull request does not authorize merging or deployment.

## Completion

- Run the smallest relevant test or verification set after changes.
- Never claim success based only on code inspection when executable
  verification is available.
