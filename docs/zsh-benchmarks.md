# Zsh benchmarks on this Mac

See the [Zsh guide](../zsh/README.md#checking-changes) for the test procedure.

## Mac measurements, 17 December 2026

Twenty PTY runs per mode, median / p95 in milliseconds. Ten logical CPUs, load 9.2–9.9. The session started on AC and later reported battery power. Ready mode acknowledges the edit before timing the key. Queued mode includes input processing. Cold mode resets shell caches while keeping installed tools. These tests exclude GUI rendering.

| Action | Warm ready | Warm queued | Cold ready |
|---|---:|---:|---:|
| First command | 253.7 / 327.6 | 261.0 / 409.7 | 473.1 / 617.2 |
| First Tab | 1.0 / 1.9 | 1.6 / 3.2 | 1.3 / 2.7 |
| Second Tab | 1.1 / 1.7 | 1.8 / 3.8 | 1.4 / 2.2 |
| cd /tmp | 73.4 / 90.1 | 82.3 / 127.4 | 79.2 / 98.3 |
| cd repo | 76.6 / 110.5 | 93.8 / 176.6 | 81.5 / 130.0 |

Run each command from a provisioned login shell.

```sh
dots bench --ready --runs 20
dots bench --runs 20
dots bench --ready --cold --runs 20
dots bench --large
dots bench --without mise --ready --runs 3
```

In the short paired trial, median cd took 81.2 ms with activation and 24.8 ms without. Removing activation sacrifices project environment switching. Keep it enabled. The 10,000-file fixture took 90.2 ms to enter the project in one trial. The older five-run baselines had loads above 73, so they cannot isolate the effect of code changes.

## Mac measurements, 16 December 2026

Each cell is median / nearest-rank p95. With fewer than 20 samples the
reported p95 is the maximum. The reference is the saved pre-change login
configuration. Earlier exploratory first-command pairs of 656 to 544 ms
and 574 to 490 ms used an earlier harness. Keep those separate from these
measurements. The first batch preceded the final plugin-directory guard.
In the larger batch, the one-minute load average reached 126 on ten logical
CPUs. Treat the batches separately. Other workloads were left running.

### Warm, 10 pairs

| Metric | Original ms | Sheldon setup ms |
| --- | ---: | ---: |
| prompt paint | 86.1 / 109.8 | 38.1 / 44 |
| first command | 658 / 712 | 449 / 748.3 |
| key echo | 3.4 / 52.4 | 15.2 / 50.5 |
| command | 62.1 / 78.3 | 57.3 / 98.8 |
| first Tab | 49.4 / 67.2 | 17.5 / 40.2 |
| cd | 158 / 200.7 | 157.9 / 217.7 |

### Fresh caches, 5 pairs

| Metric | Original ms | Sheldon setup ms |
| --- | ---: | ---: |
| prompt paint | 2312.9 / 2465.9 | 1931.1 / 2287 |
| first command | 2354.7 / 2508.2 | 1970.5 / 2327.9 |
| key echo | 3.3 / 160.1 | 3.7 / 4.2 |
| command | 54.1 / 73.1 | 51 / 53.2 |
| first Tab | 49.1 / 106.5 | 47.3 / 76.8 |
| cd | 170.7 / 173.4 | 148.3 / 230.6 |

### Busy Mac, warm, 20 pairs

| Metric | Original ms | Sheldon setup ms |
| --- | ---: | ---: |
| prompt paint | 108.1 / 160.5 | 42.8 / 54.5 |
| first command | 1185.5 / 1682.5 | 940 / 1275.2 |
| key echo | 3.7 / 59.4 | 4.2 / 34.8 |
| command | 63 / 249.3 | 119 / 332.5 |
| first Tab | 119.6 / 245 | 127.5 / 236.7 |
| cd | 264.8 / 404.7 | 262.3 / 507.3 |

### Busy Mac, fresh caches, 6 pairs

| Metric | Original ms | Sheldon setup ms |
| --- | ---: | ---: |
| prompt paint | 5203.4 / 5390.6 | 5059.7 / 5392.7 |
| first command | 5334.4 / 5492.3 | 5234.3 / 5562 |
| key echo | 4.6 / 294.7 | 8.1 / 207.6 |
| command | 141.9 / 434.6 | 146.5 / 436.6 |
| first Tab | 84.9 / 252.4 | 129.5 / 362.7 |
| cd | 317.4 / 364.6 | 334.1 / 479.3 |

The first-command median improved 31.8% warm and 16.3% cold in the first
batch, then 20.7% warm and 1.9% cold under load. The faster prompt can
appear before commands execute. Warm first-command p95 rose in the smaller
batch. Key echo varied, and the busy run showed slower command redraws.
The sub-100 ms target remains unmet for actual command execution.

### What made a difference

With equivalent static plugin sets, one six-pair trial measured 552 ms for
Sheldon and 566 ms for Antidote. A second using separate pinned checkouts
measured 665 and 639 ms respectively. The loader alone was inconclusive.
With the pinned vi-mode widget optimization, the final six-pair rollback
comparison measured 405 ms for Sheldon and 493 ms for Antidote. Compiling
the bundle saved about 11 ms in one trial and slowed cd. Deferring Kubernetes
context lost both trials. Neither experiment shipped.

A profile attributed about 97 ms to Kubernetes context, 70 ms to the mise
hook and 49 ms to Taskwarrior. The local SDK lookup cost about 14 ms.
These vary with machine state. Keep dynamic environment and session state
fresh. Rebuilding completion data dominates fresh-cache runs.

## Follow-up profiling

The next pass compares the saved d67f5d4 shell on the same ten-core Mac
with the changes below. Keep these results separate from the original
Antidote comparison. The Mac was running other CPU-heavy workloads.

- A fresh profile attributed 2.71 seconds to `compdump`. The shell now
  registers completions and checks permissions before accepting input, then
  runs the standard [Zsh completion writer](https://zsh.sourceforge.io/Doc/Release/Completion-System.html)
  in a background subshell. A concurrent shell can rebuild while the first
  writer finishes. It never needs to read a placeholder. A byte comparison
  found identical dumps and the same 2,032 registrations in both shells.
- The pinned [autosuggestions plugin](https://github.com/zsh-users/zsh-autosuggestions)
  fetches suggestions asynchronously, but the parent waits for the worker's
  PID. A [ZLE redraw](https://zsh.sourceforge.io/Doc/Release/Zsh-Line-Editor.html)
  now shows the edit before the handshake. The benchmark records both
  repeated typing and submission, following [zsh-bench](https://github.com/romkatv/zsh-bench)'s
  distinction between input and command latency.
- Generating mise activation and the Atuin UUID concurrently with plugins
  tied the control at 985 versus 984 ms across eight warm pairs. This added
  complexity without a repeatable benefit. The shell still uses normal
  [mise activation](https://mise.jdx.dev/cli/activate.html). The
  [mise cache settings](https://mise.jdx.dev/configuration/settings.html#env_cache)
  can delay updates or miss changes in dotenv or sourced files, so this
  configuration keeps the default dynamic checks.
- The isolated Homebrew test compared PATH, FPATH, MANPATH, INFOPATH and
  the three Homebrew directory variables. A cached setup took about 0.4 ms
  versus 22 ms to run Homebrew. This only affects shells needing setup.

Four cold pairs ran with a one-minute load average of 78.5 to 88.0.
Seven warm pairs ran at 88.5 to 94.0. Each cell is median / p95 in ms.
With these small samples the p95 is the worst observation.

| Metric | Cold before | Cold after | Warm before | Warm after |
| --- | ---: | ---: | ---: | ---: |
| prompt paint | 5923.9 / 6536.4 | 3208.6 / 3859.2 | 38.5 / 107.7 | 42.1 / 60.4 |
| first command | 6016.0 / 6594.6 | 3343.6 / 4167.3 | 885.2 / 1468.5 | 923.2 / 1253.5 |
| key echo | 115.4 / 268.0 | 1.8 / 208.6 | 3.6 / 162.9 | 1.6 / 278.5 |
| command | 67.3 / 98.1 | 102.7 / 388.4 | 101.3 / 162.4 | 89.0 / 190.1 |
| first Tab | 93.2 / 129.9 | 119.0 / 339.7 | 102.6 / 164.6 | 91.5 / 137.8 |
| cd | 221.9 / 354.4 | 267.3 / 283.7 | 242.0 / 276.9 | 259.7 / 344.7 |
| typing median | 4.2 / 6.7 | 1.6 / 1.8 | 4.0 / 5.8 | 1.5 / 1.9 |
| submit | 54.1 / 159.1 | 54.0 / 57.4 | 55.4 / 65.2 | 61.7 / 122.1 |

Cold first-command time fell 44%. The first cold Tab and following command
were slower while the writer was active. Repeated typing improved in both
runs. Warm first-command time showed no reliable improvement and the
median rose 4%. Warm cd and submission also rose. Rerun on an idle Mac
before attributing small changes to a specific optimization.

## Completion and editor experiments

These trials compare against the preceding Sheldon configuration (e7b4690)
on the same Mac, with the same local overrides. The machine was still busy.

- The first five cold pairs with a prebuilt completion index and redraw
  hooks cut median first command from 4,294 to 2,743 ms. The index matched
  the regular dump byte for byte with 2,032 registrations.
- The redraw hooks cut median typing from 3.6 to 1.3 ms across eight warm
  pairs, but first command rose from 1,422 to 1,655 ms. After adding native
  session IDs another seven pairs measured 1.7 to 0.7 ms typing and 1,047
  to 1,417 ms first command. First Tab rose from 193 to 325 ms. The hooks
  are opt-in. Six pairs with upstream highlighting measured 1,049 to
  1,134 ms first command and 1,300 to 1,264 ms p95. There is no demonstrated
  warm startup gain over the previous Sheldon setup.
- A trial generated 2,000 distinct, correctly formatted session IDs.
  Native generation averaged about 2 ms including sourcing the helper,
  versus 47 ms for ten samples of the external command. A synchronous
  history lookup took up to 148 ms per miss on a synthetic 100,000-entry
  history. Suggestions stay asynchronous.
- Homebrew Zsh 5.9.2 with its own completion library measured 1,506 ms
  versus Apple's 1,257 ms across six warm pairs. First Tab took 147 versus
  86 ms. The login shell stays unchanged.

With the upstream highlighter and session change, four fresh-cache pairs
against e7b4690 measured 2,913 to 1,798 ms for the first command (38% faster)
and 295 to 129 ms for first Tab. Submission rose from 64 to 96 ms.

### Final defaults versus the saved original

The original Antidote setup and final Sheldon setup used the same PTY
harness, Apple Zsh and live .zshenv. Each column shows median / p95 in ms.
These are small samples under load. The p95 is the worst run in each column.

| Metric | Warm original | Warm final | Cold original | Cold final |
| --- | ---: | ---: | ---: | ---: |
| prompt paint | 107.5 / 129.6 | 39.7 / 45.1 | 5842.9 / 8410.7 | 2011.3 / 2166.1 |
| first command | 1315.3 / 1916.5 | 1009.0 / 1149.0 | 6010.6 / 8613.9 | 2106.3 / 2217.9 |
| key echo | 3.9 / 5.1 | 3.2 / 213.3 | 5.5 / 291.8 | 1.6 / 2.0 |
| command | 60.8 / 128.6 | 99.4 / 157.8 | 160.7 / 342.9 | 105.2 / 290.1 |
| first Tab | 97.2 / 268.1 | 86.1 / 146.8 | 101.9 / 242.3 | 198.5 / 293.8 |
| cd | 289.0 / 450.7 | 264.7 / 438.6 | 378.9 / 460.6 | 330.3 / 400.9 |
| typing median | 4.9 / 10.1 | 1.5 / 1.7 | 5.8 / 10.8 | 1.7 / 1.8 |
| submit | 66.1 / 413.7 | 58.1 / 144.4 | 65.2 / 142.9 | 81.1 / 141.7 |

Six warm pairs ran at load averages of 69.6 to 71.8 on ten logical CPUs.
Four cold pairs ran at 71.8 to 78.5. The median first command improved
23% warm and 65% cold. Repeated typing improved 69% warm. The warm no-op,
worst first key, cold Tab and cold submission regressed. The warm prompt
appeared in 40 ms, but the queued command still took about a second.

## 17 December 2026 · startup and directory hooks

On the same Mac, alternate the previous and revised global mise configuration and Sheldon bundle. Give each side its own warm cache. Keep project activation, Zoxide and Atuin enabled. The previous SDK template invoked xcrun. The new one resolves the selected Xcode SDK directly when possible. The generated Git help widget now invokes its helper on demand and the matching Atuin 18 hook disowns its history writer directly.

| Median ms | Before | After |
|---|---:|---:|
| Zsh initialization, interactive command mode | 230.2 | 210.1 |
| CPU time for that shell and waited children | 169.7 | 151.9 |
| First command in a login PTY | 385.3 | 406.9 |
| First simple Tab | 1.9 | 1.1 |
| Change to /tmp | 109.7 | 104.5 |
| Return home | 99.5 | 89.5 |
| Enter dotfiles | 106.5 | 103.3 |
| Enter zsh subdirectory | 116.6 | 104.1 |

The command-mode test used 20 samples per side after warmup and verified Sheldon, SDKROOT and the mise hook. The PTY test used 10 samples per side with acknowledged input, completion and working-directory checks. One-minute load ranged from 120 to 107 at the endpoints. An earlier trial before the Atuin change showed first command improving from 459 to 339 ms. The reversal under load makes interactive startup inconclusive. Treat these as loaded-machine observations. The 100 ms first-command and 15 ms ordinary directory targets remain unmet.

Use `dots bench --ready --runs 20` on a quiet machine and repeat with `--compare` after saving a reference with `--apply`. Run `dots bench --plugins --runs 5` for synchronous source durations, `dots profile --scans` for measured completion work and `dots bench --navigation --large` for trusted environment and worktree checks. Bundle generation is reversible with `dots plugins --rollback --apply` while the previous generation still matches the manifest.
