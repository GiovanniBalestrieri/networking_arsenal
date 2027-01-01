<p align="center">
  <img src="assets/header.svg" alt="NETWORKING ARSENAL in neon figlet letters over a synthwave sunset with palm trees" width="100%">
</p>

# networking_arsenal

**English** | [Italiano](README.it.md)

[![CI](https://github.com/GiovanniBalestrieri/networking_arsenal/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/GiovanniBalestrieri/networking_arsenal/actions/workflows/ci.yml)
[![Release workflow](https://github.com/GiovanniBalestrieri/networking_arsenal/actions/workflows/release.yml/badge.svg)](https://github.com/GiovanniBalestrieri/networking_arsenal/actions/workflows/release.yml)
[![Latest release](https://img.shields.io/github/v/release/GiovanniBalestrieri/networking_arsenal)](https://github.com/GiovanniBalestrieri/networking_arsenal/releases/latest)
[![License: GPL v3 or later](https://img.shields.io/badge/license-GPLv3%2B-blue)](LICENSE)
![Bash](https://img.shields.io/badge/bash-5%2B-4EAA25?logo=gnubash&logoColor=white)
![Platforms](https://img.shields.io/badge/platform-Kali%20%7C%20Debian%20%7C%20Ubuntu-557C94?logo=linux&logoColor=white)

Learn how networks work, find out why one is broken and test how well it is
protected. The repository combines a course in three levels with Bash tools for
Ethernet and Wi-Fi, all for Ubuntu, Debian and Kali Linux.

![Two routers, each with a wired and a Wi-Fi network](assets/level-3.svg)

- [What is inside](#what-is-inside)
- [Learning path](#learning-path)
- [Play the game](#play-the-game)
- [Quick start](#quick-start)
- [With or without sudo](#with-or-without-sudo)
- [Agent skills and tools](#agent-skills-and-tools)
- [Roadmap](#roadmap)
- [Development](#development)
- [Contributing](#contributing)
- [License](#license)

## What is inside

| Folder | Content |
|---|---|
| [`courses/`](courses/README.md) | Lectures and exercises, levels 1 to 3 |
| [`game/`](game/README.md) | Interactive missions on a simulated network |
| [`diagnostics/ethernet/`](diagnostics/ethernet/README.md) | Test sockets, trace cables, find devices |
| [`diagnostics/wireless/`](diagnostics/wireless/README.md) | Check Wi-Fi signal, security and packet loss |
| [`security/`](security/README.md) | Defensive test scenarios, levels 1 to 3 |
| `assets/` | Network diagrams and images |
| `lib/`, `tests/` | Shared functions and the test suite |
| `.agents/skills/` | Instructions for coding agents |

## Learning path

| Level | Course | Then practise security |
|:---:|---|---|
| 1 | [Your first network](courses/level-1/README.md): laptop, desktop, switch, router, SSH | [Know what you expose](security/level-1/README.md) |
| 2 | [Servers](courses/level-2/README.md): frontend, backend, ports, errors | [Harden a server](security/level-2/README.md) |
| 3 | [Larger networks](courses/level-3/README.md): several routers, Wi-Fi, routes | [Survive an overload](security/level-3/README.md) |

Every computer in the course runs Ubuntu for now. A Windows desktop is on the
[roadmap](#roadmap).

Here to fix a connection? Go to [Quick start](#quick-start).

## Play the game

Learn by doing on a simulated network, in the terminal or the browser. You type
Linux commands, solve 40 missions and pass three levels. Nothing reaches a real
network, and you need neither sudo nor extra packages.

```bash
./play.sh        # terminal
./play.sh web    # browser, on this computer
./play.sh --lang it    # in Italian
```

Type `mission` to read the task, `hint` if you are stuck and `quit` to leave.
[How the game works and how to add a level](game/README.md).

## Quick start

```bash
git clone https://github.com/GiovanniBalestrieri/networking_arsenal.git
cd networking_arsenal
./diagnostics/ethernet/nosudo-debug.sh    # wired connection
./diagnostics/wireless/wifi-check.sh      # Wi-Fi connection
```

To test a wall socket for internet access, install the tools and run `netcheck.sh`:

```bash
./install-tools.sh
./diagnostics/ethernet/netcheck.sh -d -l "Floor 2, desk 3"
```

## With or without sudo

> [!TIP]
> **No admin password? You can still debug the network.** `nosudo-debug.sh` needs
> `bash`, `ip` and `ping`, which most Linux systems include, so you can skip
> `install-tools.sh`.

| Without sudo | With sudo |
|---|---|
| `nosudo-debug.sh`: full report on the wired network | `port-blink.sh`: blink your port on the switch |
| `netcheck.sh`: test for internet access | `switch-id.sh`: name the switch and port |
| `cable-watch.sh`: beep when the link changes | `dhcp-servers.sh`: find a second router |
| `lan-scan.sh`: list devices | `lan-scan.sh`: list devices with MAC and vendor |
| `wifi-check.sh`: check the Wi-Fi connection | `install-tools.sh`: install packages with `apt` |

## Agent skills and tools

You can let a coding agent run the diagnosis. Open it in this folder and
describe the problem. The repo includes instructions for these tools:

| Agent | Instructions | Skills |
|---|---|---|
| Claude Code | `CLAUDE.md`, which imports `AGENTS.md` | `.claude/skills` |
| OpenCode | `AGENTS.md` | `.agents/skills` |
| Codex | `AGENTS.md` | `.agents/skills` |
| Grok Build | `AGENTS.md` | `.agents/skills` |

| Skill | Use it to |
|---|---|
| [`network-debug`](.agents/skills/network-debug/SKILL.md) | Find out why a socket has no internet |
| [`network-game`](.agents/skills/network-game/SKILL.md) | Play the course, or tutor a learner |
| [`cable-tracing`](.agents/skills/cable-tracing/SKILL.md) | Match a cable with its switch port |

Example requests:

```text
This wall socket has no internet. Find out why without using sudo.
Help me find which switch port this cable goes to. A colleague is at the switch.
Read logs/cables.csv and list the sockets that failed, grouped by cause.
```

Commands that suit an agent, because they end without input and return a clear
result:

| Goal | Command | Read |
|---|---|---|
| Current state | `./diagnostics/ethernet/nosudo-debug.sh -q` | `[ OK ]`, `[WARN]` and `[FAIL]` lines |
| Internet test | `./diagnostics/ethernet/netcheck.sh -d -l "Desk 3"` | [Exit code](diagnostics/ethernet/README.md#testing-a-socket) |
| Nearby devices | `./diagnostics/ethernet/nosudo-debug.sh` | IP and MAC list |
| Link changes | `timeout 120 ./diagnostics/ethernet/cable-watch.sh` | Times of `link UP` and `link DOWN` |
| Wi-Fi state | `./diagnostics/wireless/wifi-check.sh` | Exit code |
| Play one line | `./play.sh do "ip addr" --json` | `output` and `status` |
| Past results | `cat logs/cables.csv` | One row per labelled test |

A script can branch on the exit code:

```bash
./diagnostics/ethernet/netcheck.sh -d -l "Desk 3"
case $? in
  0) echo "Socket ready" ;;
  1) echo "Check the cable" ;;
  2|3) echo "Check the switch and DHCP" ;;
  4) echo "Check the router's WAN line" ;;
  *) echo "Read the output above" ;;
esac
```

The instructions tell agents to ask before they change the wired profile, cut a
link or use `sudo`. Run `sudo` commands in your own terminal and keep your
password out of the chat.

## Roadmap

**Now:** the laptops, desktops and servers in the course run Ubuntu.

**Planned:** a Windows desktop joins the network, and you repeat the same checks
from it. These built-in Windows commands cover the level 1 and 2 tasks:

| Task | Ubuntu | Windows (PowerShell) |
|---|---|---|
| Address and gateway | `ip addr`, `ip route` | `ipconfig` |
| Reach a machine | `ping -c 3 <host>` | `ping <host>` |
| Routers on the way | `traceroute <host>` | `tracert <host>` |
| Look up a name | `dig <name>` | `Resolve-DnsName <name>` |
| Test one port | `nmap -p 22 <host>` | `Test-NetConnection <host> -Port 22` |
| Listening ports | `ss -tln` | `Get-NetTCPConnection -State Listen` |
| Remote shell | `ssh user@host` | `ssh user@host` |

The Bash scripts do not support Windows yet.

## Development

Install the tools with `sudo apt install make bats shellcheck`.

```bash
make lint   # ShellCheck
make test   # Bats and Python tests
```

The tests replace `ip`, `ping`, `nmcli`, `dig` and `curl` with the fakes in
`tests/mocks`, so they run without a cable and leave your network settings
alone. They do not cover the network traffic of the root scripts.

GitHub Actions runs both on pull requests and on pushes to `main`, `develop` and
release branches. The tests run on Ubuntu 22.04, Ubuntu 24.04, Debian 12 and
Kali.

## Contributing

[![Branching model: features merge into develop, releases go to main](assets/branching.svg)](CONTRIBUTING.md)

`main` holds stable, tagged releases and `develop` holds ongoing work. Branch
from `develop` as `feature/<name>` and open your pull request there. Merged
branches stay in the repository. [CONTRIBUTING.md](CONTRIBUTING.md) explains the
workflow and the release steps.

## License

Copyright 2027 Giovanni Balestrieri and contributors.

This project is free software: anyone can use, change, share and sell it under
the [GNU General Public License](LICENSE), version 3 or later. If you distribute
it, share the source under the same license and keep the credits in
[NOTICE](NOTICE).

First developed for the
[Pesco Innovation Hub](https://pescoinnovationhub.com) community.

## Permitted use

Run these scripts on networks you administer or have permission to test.
