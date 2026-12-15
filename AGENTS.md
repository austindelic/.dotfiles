# Dotfiles

- Work in the app's source folder here. Most files in the home directory link
  directly to this checkout. Check `mise dot status` before changing deployments.
- Define links in `mise/conf.d/dotfiles.toml`, packages in
  `mise/conf.d/packages.toml` and development tools in `mise/config.toml`.
- Keep maintenance commands in `.mise/tasks/`. Preview changes by default and
  require an explicit `--apply` for writes to the live machine.
- Run `mise run test` for deployment changes and `mise run doctor` on a
  provisioned Mac. Keep credentials, local overrides and app state out of Git.
