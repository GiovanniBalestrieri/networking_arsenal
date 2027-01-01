# Instructions for coding agents

A networking course, security scenarios and Bash tools for Ethernet and Wi-Fi. This
file applies to Claude Code, OpenCode, Codex and Grok Build. `CLAUDE.md` imports
it, so edit only this file.

## Layout

| Path | Content |
|---|---|
| `courses/level-N/` | Lectures and exercises |
| `game/` | Simulated network, terminal and browser game; its README is the contract |
| `security/level-N/` | Defensive test scenarios |
| `diagnostics/ethernet/`, `diagnostics/wireless/` | One script per task, run from any directory |
| `lib/common.sh` | Shared helpers: output, card detection, link check |
| `tests/` | Bats tests; `tests/mocks` holds fake network commands |
| `.agents/skills/` | Skills for debugging a network; `.claude/skills` links here |
| `assets/` | README images |

## Commands

```bash
make lint   # ShellCheck
make test   # Bats and Python unittest
```

Run both before each commit.

## Code rules

- Put the SPDX and copyright lines at the top of each new script.
- Start each script with its purpose, usage and exit codes.
- Use the helpers in `lib/common.sh` for output and card detection.
- Bind each probe to the wired card (`ping -I`, `curl --interface`). Otherwise
  Wi-Fi can answer and hide a dead cable.
- Restore any network setting a script changes, including after Ctrl+C.
- Keep `nosudo-debug.sh` free of `sudo` and of packages beyond `ip` and `ping`.
- Read card state through `$SYS_NET`, so tests can replace it.
- Add a test for each new behaviour. Tests must not touch the real network.
- Comment the reason for a choice. Skip comments that repeat the code.

## Course rules

- Each level has a diagram in `assets/`, a lecture, commands, exercises with
  hidden answers and a checklist. Use the addresses from its diagram.
- In `security/`, name the setting to review and the reason. Do not include
  configuration files or tools that attack a target.
- State that tests need permission wherever a lesson scans or loads a machine.

## Game rules

- `game/engine.py` uses no file, network, process or clock access.
- Each mission has a `solution` that the tests play.
- Tasks do not reveal the answer, and hints name the command.

## Translation rules

- English is the source. Lessons have an Italian copy, `README.it.md`, next to them.
- Change both languages in the same pull request, including `game/levels/it/`.
- Keep commands, addresses and file names unchanged.

## Public repository

- Never commit names of people, companies, clients or sites, real MAC or public
  IP addresses, Wi-Fi names, passwords or captures.
- In examples use `192.168.1.0/24`, `192.0.2.0/24` and `02:00:00:00:00:01`.
- Results belong in `logs/`, which git ignores.

## Git

- Branch from `develop` as `feature/<name>` and open the pull request to
  `develop`. Never commit to `main` or `develop` directly.
- Use merge commits. Do not squash, force-push or delete merged branches.
- Publish a release or tag only when a maintainer asks.
- See [CONTRIBUTING.md](CONTRIBUTING.md) for the release steps.

## Running the scripts

- Work only on networks the user administers or may test.
- Start with `./diagnostics/ethernet/nosudo-debug.sh`, which changes nothing.
- Ask before `netcheck.sh -d` (replaces the wired profile during the test),
  `port-blink.sh` (cuts the link) and any `sudo` command. Never ask for a password in chat.
