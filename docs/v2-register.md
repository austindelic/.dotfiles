# Dotfiles 2.0 implementation register

This register tracks the additional 200 requests separately from the original 160. Original ranges indicate related work. Implemented denotes a code or documentation path. It does not certify live validation. All 200 have implementation paths. The public installation passed on demand. Automatic delivery of the Monday trigger remains unconfirmed. The evidence labels distinguish simulated integrations from trials on a provisioned Mac. See [validation and release limits](v2.md#validation-and-release-limits).

## Profiles · original 011–018

.mise/v2/profiles.toml and dots verify-v2

| ID | Request | State |
|---|---|---|
| V2-001 | Define a central profile manifest. | Implemented |
| V2-002 | Separate mandatory dependencies from optional capabilities. | Implemented |
| V2-003 | Create a minimal terminal-only profile. | Implemented |
| V2-004 | Create a general software development profile. | Implemented |
| V2-005 | Create a frontend and web development profile. | Implemented |
| V2-006 | Create an AI engineering profile. | Implemented |
| V2-007 | Create a creative production profile. | Implemented |
| V2-008 | Create a hardware engineering profile. | Implemented |
| V2-009 | Create a mobile development profile. | Implemented |
| V2-010 | Support combining profiles without duplicate dependencies. | Implemented |

## Setup · 009–020

dots setup --ci and .mise/v2/public.zsh

| ID | Request | State |
|---|---|---|
| V2-011 | Create an interactive `dots setup` command. | Implemented · Interactive Gum trial |
| V2-012 | Detect macOS version and CPU architecture. | Implemented |
| V2-013 | Detect existing package managers and installations. | Implemented |
| V2-014 | Check prerequisites before installation. | Implemented |
| V2-015 | Allow multiple profile selection through Gum. | Implemented · Selected developer and ai in a PTY |
| V2-016 | Estimate package count and download requirements. | Implemented · Missing runtime counts, optional archive sizes and direct package bound |
| V2-017 | Preview every planned configuration change. | Implemented |
| V2-018 | Support interrupted installation recovery. | Implemented |
| V2-019 | Provide a non-interactive installation mode for CI. | Implemented |
| V2-020 | Generate a personalised post-installation checklist. | Implemented |

## Machine choices · 010–018

dots machine info and dots profiles

| ID | Request | State |
|---|---|---|
| V2-021 | Create private machine-specific configuration. | Implemented |
| V2-022 | Support laptop and desktop variations. | Implemented |
| V2-023 | Support work and personal configurations. | Implemented |
| V2-024 | Detect available hardware capabilities. | Implemented |
| V2-025 | Support machine-specific package exclusions. | Implemented |
| V2-026 | Support local application preferences. | Implemented |
| V2-027 | Support partial installations on secondary Macs. | Implemented |
| V2-028 | Explain why a tool is installed on a particular machine. | Implemented |
| V2-029 | Preview differences between two machine configurations. | Implemented · Private TOML pair with redacted preferences |
| V2-030 | Allow safe profile upgrades without overwriting existing configuration. | Implemented |

## Reproduction · 031–040

dots machine inventory, profiles report, update, verify-v2 and doctor

| ID | Request | State |
|---|---|---|
| V2-031 | Generate an inventory of installed tool versions. | Implemented |
| V2-032 | Record supported macOS versions. | Implemented |
| V2-033 | Detect unpinned runtime dependencies. | Implemented |
| V2-034 | Verify lockfiles against declared tools. | Implemented |
| V2-035 | Detect packages managed by multiple installation methods. | Implemented |
| V2-036 | Identify dependencies that require private access. | Implemented |
| V2-037 | Generate reproducibility reports for each profile. | Implemented |
| V2-038 | Add dependency update previews with version differences. | Implemented |
| V2-039 | Support restoring previous tool declarations and locks together. | Implemented |
| V2-040 | Build a clean-machine reproducibility test. | Implemented · Isolated double install passed locally and on hosted macOS |

## Preferences · 110

dots macos diff and disposable defaults tests

| ID | Request | State |
|---|---|---|
| V2-041 | Manage Dock position, size and behaviour. | Implemented |
| V2-042 | Manage Finder presentation and navigation. | Implemented |
| V2-043 | Configure screenshot location and format. | Implemented |
| V2-044 | Configure keyboard repeat behaviour. | Implemented |
| V2-045 | Manage trackpad preferences. | Implemented |
| V2-046 | Configure Mission Control preferences. | Implemented |
| V2-047 | Manage menu bar preferences. | Implemented |
| V2-048 | Configure desktop icon visibility. | Implemented |
| V2-049 | Detect configuration changes following macOS upgrades. | Implemented · Simulated version drift |
| V2-050 | Record previous values and provide per-setting restoration. | Implemented |

## Displays · 101–110

dots displays list and simulated recovery

| ID | Request | State |
|---|---|---|
| V2-051 | Detect connected external monitors. | Implemented |
| V2-052 | Save named display arrangements locally. | Implemented · Display fixture only. Physical layout trial pending |
| V2-053 | Support a laptop-only setup. | Implemented · Display fixture only. Physical layout trial pending |
| V2-054 | Support a desk setup. | Implemented · Display fixture only. Physical layout trial pending |
| V2-055 | Support a presentation setup. | Implemented · Display fixture only. Physical layout trial pending |
| V2-056 | Support an ultrawide monitor configuration. | Implemented · Display fixture only. Physical layout trial pending |
| V2-057 | Preview resolution and refresh-rate changes. | Implemented · Display fixture only. Physical layout trial pending |
| V2-058 | Handle disconnected or unrecognised monitors gracefully. | Implemented · Display fixture only. Physical layout trial pending |
| V2-059 | Provide automatic recovery from failed display changes where supported. | Implemented · Display fixture only. Physical layout trial pending |
| V2-060 | Test repeated application without unnecessary changes or authentication prompts. | Implemented · Display fixture only. Physical layout trial pending |

## Window management · 101–110

dots windows config and check

| ID | Request | State |
|---|---|---|
| V2-061 | Create an optional AeroSpace profile. | Implemented · Generated AeroSpace rules tested. Live macOS trial pending |
| V2-062 | Define persistent named workspaces. | Implemented · Generated AeroSpace rules tested. Live macOS trial pending |
| V2-063 | Add consistent workspace-switching shortcuts. | Implemented · Generated AeroSpace rules tested. Live macOS trial pending |
| V2-064 | Add matching move-window shortcuts. | Implemented · Generated AeroSpace rules tested. Live macOS trial pending |
| V2-065 | Create application-to-workspace rules. | Implemented · Generated AeroSpace rules tested. Live macOS trial pending |
| V2-066 | Support floating windows for application dialogs. | Implemented · Generated AeroSpace rules tested. Live macOS trial pending |
| V2-067 | Add application-specific exceptions for creative tools. | Implemented · Generated AeroSpace rules tested. Live macOS trial pending |
| V2-068 | Handle laptop and external display transitions. | Implemented · Generated AeroSpace rules tested. Live macOS trial pending |
| V2-069 | Add a temporary window-management disable mode. | Implemented · Generated AeroSpace rules tested. Live macOS trial pending |
| V2-070 | Detect shortcut conflicts with Karabiner, Ghostty and Zed. | Implemented · Explicit conflicts from all three config formats tested |

## Workspaces · 071–080

dots workspace and the service fixture

| ID | Request | State |
|---|---|---|
| V2-071 | Support a declarative project workspace file. | Implemented |
| V2-072 | Launch relevant applications together. | Implemented |
| V2-073 | Arrange windows through AeroSpace when available. | Implemented · Focus invocation and routing rules tested in fixtures |
| V2-074 | Start explicitly selected project tasks. | Implemented |
| V2-075 | Wait for development services before opening previews. | Implemented |
| V2-076 | Reconnect to existing sessions without duplicating services. | Implemented |
| V2-077 | Support project-specific browser URLs. | Implemented |
| V2-078 | Add multiple named layouts per project. | Implemented · Three Zellij layouts and reconnect arguments tested |
| V2-079 | Track processes launched by the workspace. | Implemented |
| V2-080 | Provide graceful shutdown of workspace-owned processes. | Implemented |

## Palette · 081–090

dots palette with the resource name

| ID | Request | State |
|---|---|---|
| V2-081 | Add searchable running processes. | Implemented |
| V2-082 | Add listening port discovery. | Implemented |
| V2-083 | Add Git branch and worktree selection. | Implemented |
| V2-084 | Add recent project selection. | Implemented |
| V2-085 | Add running Zellij session selection. | Implemented |
| V2-086 | Add Docker container selection. | Implemented · Real fzf with fixture container rows |
| V2-087 | Add Homebrew service management. | Implemented · Service allowlist and restart tested without changing live services |
| V2-088 | Add launchd service inspection. | Implemented |
| V2-089 | Add searchable mise tasks with descriptions. | Implemented |
| V2-090 | Add searchable dotfiles documentation and shortcuts. | Implemented |

## Git · 061–080

dots palette worktrees, health, history and changes

| ID | Request | State |
|---|---|---|
| V2-091 | Create a searchable worktree dashboard. | Implemented |
| V2-092 | Show branch tracking status accurately. | Implemented |
| V2-093 | Display uncommitted and unpushed changes. | Implemented |
| V2-094 | Show local repositories awaiting attention. | Implemented |
| V2-095 | Add interactive commit history inspection. | Implemented |
| V2-096 | Add branch comparison shortcuts. | Implemented |
| V2-097 | Add a pull request selection interface. | Implemented · Real fzf with fixture PR rows |
| V2-098 | Associate worktrees with workspace sessions. | Implemented |
| V2-099 | Detect abandoned worktrees and explain cleanup risks. | Implemented · HEAD reflog age and dirty or unpublished warnings. Heuristic only |
| V2-100 | Add a repository health overview. | Implemented |

## Editors · 091–100

dots editors and .mise/editor

| ID | Request | State |
|---|---|---|
| V2-101 | Declare required Zed extensions. | Implemented |
| V2-102 | Split extensions by development profile. | Implemented |
| V2-103 | Configure language servers consistently. | Implemented · Profile-based language server exports for both editors |
| V2-104 | Centralise formatter preferences. | Implemented |
| V2-105 | Add reusable project task templates. | Implemented |
| V2-106 | Create a shared snippet collection. | Implemented · Clean Neovim expansion and identical Zed JSON |
| V2-107 | Align equivalent Zed and Neovim shortcuts. | Implemented · Task, test and diagnostics bindings |
| V2-108 | Detect missing editor dependencies. | Implemented |
| V2-109 | Add fresh installation tests for editor configuration. | Implemented · Fresh headless Neovim with synthetic HOME and Zed settings checks |
| V2-110 | Preserve private editor configuration during upgrades. | Implemented |

## Agents · 151–160

dots ai, skills and context

| ID | Request | State |
|---|---|---|
| V2-111 | Maintain a shared inventory of installed AI tools. | Implemented |
| V2-112 | Centralise reusable agent instructions. | Implemented |
| V2-113 | Validate skill installation and compatibility. | Implemented |
| V2-114 | Maintain a portable inventory of MCP integrations. | Implemented · Portable command references matched without exposing private arguments |
| V2-115 | Detect missing agent dependencies. | Implemented |
| V2-116 | Support project-specific AI capabilities. | Implemented |
| V2-117 | Generate private, structured project handoff notes. | Implemented |
| V2-118 | Provide isolated, explicitly created agent worktrees. | Implemented |
| V2-119 | Inspect local model availability and resource requirements. | Implemented · Loopback model weights and memory estimates. No inference benchmark |
| V2-120 | Detect configuration drift between supported agent environments. | Implemented · MCP inventory differences and shared skill checks |

## Timing · 041–050

dots bench and docs/zsh-benchmarks.md

| ID | Request | State |
|---|---|---|
| V2-121 | Maintain historical shell startup measurements. | Implemented |
| V2-122 | Maintain historical first-Tab completion measurements. | Implemented |
| V2-123 | Track repeated Tab completion latency. | Implemented |
| V2-124 | Track directory-change latency. | Implemented |
| V2-125 | Measure entering projects with mise environments. | Implemented |
| V2-126 | Measure entering large Git repositories. | Implemented |
| V2-127 | Measure first-command readiness. | Implemented |
| V2-128 | Separate cold and warm cache results. | Implemented |
| V2-129 | Calculate median and 95th-percentile performance. | Implemented |
| V2-130 | Compare plugin changes against an established baseline. | Implemented |

## Diagnostics · 041–060

dots profile, bench --without and bench --report

| ID | Request | State |
|---|---|---|
| V2-131 | Identify expensive Zsh startup functions. | Implemented |
| V2-132 | Measure individual plugin startup contributions. | Implemented · Timed active Sheldon sources in a PTY |
| V2-133 | Detect repeated command initialisation. | Implemented |
| V2-134 | Identify unnecessary filesystem scans. | Implemented · Static candidates and measured completion scans |
| V2-135 | Detect expensive directory-change hooks. | Implemented |
| V2-136 | Detect duplicate PATH entries. | Implemented |
| V2-137 | Measure completion initialisation separately. | Implemented |
| V2-138 | Track idle resource consumption of optional desktop tools. | Implemented · Three process samples. Both optional apps inactive on this Mac |
| V2-139 | Compare performance with individual integrations disabled. | Implemented |
| V2-140 | Generate actionable regression reports. | Implemented |

## Status bar · 101–110

dots bar config, refresh and status

| ID | Request | State |
|---|---|---|
| V2-141 | Create an optional SketchyBar configuration. | Implemented · SketchyBar command fixture. Live rendering pending |
| V2-142 | Display active AeroSpace workspace. | Implemented · SketchyBar command fixture. Live rendering pending |
| V2-143 | Display the focused application's name. | Implemented · SketchyBar command fixture. Live rendering pending |
| V2-144 | Display active project information. | Implemented · SketchyBar command fixture. Live rendering pending |
| V2-145 | Display development server status. | Implemented · SketchyBar command fixture. Live rendering pending |
| V2-146 | Display running creative renders. | Implemented · Renderer process counts are a proxy for active jobs |
| V2-147 | Display available maintenance updates. | Implemented · On-demand Homebrew and mise snapshot |
| V2-148 | Display failures from the latest health report. | Implemented · SketchyBar command fixture. Live rendering pending |
| V2-149 | Support compact laptop and expanded desktop layouts. | Implemented · SketchyBar command fixture. Live rendering pending |
| V2-150 | Add individual widget enable and disable controls. | Implemented · SketchyBar command fixture. Live rendering pending |

## Themes · 101–110

dots theme preview and verify-v2

| ID | Request | State |
|---|---|---|
| V2-151 | Create a shared colour palette. | Implemented |
| V2-152 | Define dark and light theme variants. | Implemented |
| V2-153 | Synchronise Ghostty colours. | Implemented |
| V2-154 | Synchronise Neovim and Zed themes where practical. | Implemented · Neovim startup script and backed-up Zed settings tested in fixtures |
| V2-155 | Synchronise Zellij, Yazi and fzf colours. | Implemented · Per-app launch arguments tested in fixtures |
| V2-156 | Synchronise btop and Git diff colours. | Implemented · Isolated btop config and Git include tested in fixtures |
| V2-157 | Support optional wallpaper collections. | Implemented |
| V2-158 | Define consistent terminal typography. | Implemented |
| V2-159 | Add contrast and readability checks. | Implemented |
| V2-160 | Generate visual previews for each supported theme. | Implemented |

## Media · 131–140

dots media and .mise/v2/production.py

| ID | Request | State |
|---|---|---|
| V2-161 | Create motion graphics project templates. | Implemented |
| V2-162 | Create video production folder structures. | Implemented |
| V2-163 | Generate project-specific media inventories. | Implemented |
| V2-164 | Detect missing fonts from declared project requirements. | Implemented |
| V2-165 | Create render delivery validation profiles. | Implemented |
| V2-166 | Generate review contact sheets. | Implemented |
| V2-167 | Inspect colour space and colour metadata. | Implemented |
| V2-168 | Detect inconsistent frame rates and resolutions. | Implemented |
| V2-169 | Generate delivery manifests with checksums. | Implemented |
| V2-170 | Create archive-readiness reports. | Implemented |

## Engineering · 141–150

dots lab and .mise/v2/production.py

| ID | Request | State |
|---|---|---|
| V2-171 | Create a hardware development readiness report. | Implemented |
| V2-172 | Detect connected development boards. | Implemented · USB vendor inference tested with fixture IDs |
| V2-173 | Inventory available serial devices. | Implemented |
| V2-174 | Validate KiCad project dependencies. | Implemented · Local and variable-based KiCad library paths tested |
| V2-175 | Generate PCB design-rule reports. | Implemented |
| V2-176 | Verify optional HDL tooling. | Implemented |
| V2-177 | Validate Android SDK installations. | Implemented |
| V2-178 | Check iOS simulator and Xcode availability. | Implemented |
| V2-179 | Create disposable mobile project build tests. | Implemented |
| V2-180 | Generate engineering toolchain compatibility reports. | Implemented · Local version and toolchain probes. No attached board test |

## CI · 009–020, 031–040

validate.yml, public.zsh and verify-v2

| ID | Request | State |
|---|---|---|
| V2-181 | Test a clean public core installation in CI. | Implemented · [Public core install passed twice on main](https://github.com/austindelic/.dotfiles/actions/runs/50756982658) |
| V2-182 | Test profile combinations independently. | Implemented |
| V2-183 | Verify installation without private credentials. | Implemented |
| V2-184 | Run installation twice and detect unexpected differences. | Implemented |
| V2-185 | Test upgrading an existing installation. | Implemented |
| V2-186 | Test recovery from interrupted installation. | Implemented |
| V2-187 | Test deployment with conflicting existing files. | Implemented |
| V2-188 | Test the public template using a synthetic identity. | Implemented |
| V2-189 | Publish sanitised test summaries. | Implemented · [Hosted validation](https://github.com/austindelic/.dotfiles/actions/runs/49851876927) published a fixed summary without machine details |
| V2-190 | Run scheduled clean-machine installation verification. | Implemented · Monday 03:19 UTC schedule configured. [Manual run](https://github.com/austindelic/.dotfiles/actions/runs/50756982658) passed on main. First scheduled run unconfirmed |

## Release · 001–020

README, docs/v2.md and docs/demo.cast

| ID | Request | State |
|---|---|---|
| V2-191 | Create a visually distinctive README. | Implemented |
| V2-192 | Create a public starter configuration. | Implemented |
| V2-193 | Produce a terminal demonstration recording. | Implemented |
| V2-194 | Create a profile comparison guide. | Implemented |
| V2-195 | Publish reproducible performance results. | Implemented |
| V2-196 | Create an architecture and design decisions guide. | Implemented |
| V2-197 | Create a complete uninstall and recovery guide. | Implemented |
| V2-198 | Review licensing and third-party asset attribution. | Implemented · License and attribution review recorded. Unresolved grants block release |
| V2-199 | Review Git history, wallpapers and configuration for private material. | Implemented · History, current config and eight wallpaper previews reviewed. See release notes |
| V2-200 | Prepare a versioned public release and launch post. | Implemented |
