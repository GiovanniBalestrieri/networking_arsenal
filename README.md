<p align="center">
  <img src="assets/header.svg" alt="NETWORKING ARSENAL in neon figlet letters over a synthwave sunset with palm trees" width="100%">
</p>

# networking_arsenal

[![CI](https://github.com/GiovanniBalestrieri/networking_arsenal/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/GiovanniBalestrieri/networking_arsenal/actions/workflows/ci.yml)
[![Release workflow](https://github.com/GiovanniBalestrieri/networking_arsenal/actions/workflows/release.yml/badge.svg)](https://github.com/GiovanniBalestrieri/networking_arsenal/actions/workflows/release.yml)
[![Latest release](https://img.shields.io/github/v/release/GiovanniBalestrieri/networking_arsenal)](https://github.com/GiovanniBalestrieri/networking_arsenal/releases/latest)
[![License: GPL v3 or later](https://img.shields.io/badge/license-GPLv3%2B-blue)](LICENSE)
![Bash](https://img.shields.io/badge/bash-5%2B-4EAA25?logo=gnubash&logoColor=white)
![Platforms](https://img.shields.io/badge/platform-Kali%20%7C%20Debian%20%7C%20Ubuntu-557C94?logo=linux&logoColor=white)

Bash scripts for tracing Ethernet cables through a building and testing each
wall socket for internet access.

- [Quick start](#quick-start)
- [With or without sudo](#with-or-without-sudo)
- [Testing a socket](#testing-a-socket)
- [Tracing a cable](#tracing-a-cable)
- [Agent skills and tools](#agent-skills-and-tools)
- [Development](#development)
- [Contributing](#contributing)
- [License](#license)

## Quick start

You need a Linux laptop with an Ethernet port and NetworkManager.

```bash
git clone https://github.com/GiovanniBalestrieri/networking_arsenal.git
cd networking_arsenal
./install-tools.sh
```

Plug the laptop into a wall socket and run:

```bash
./netcheck.sh -d -l "Floor 2, desk 3"
```

```text
Testing eth0
[ OK ] Link up at 1000 Mb/s
[INFO] Requesting an address by DHCP (up to 20 s)...
[ OK ] Address 192.168.1.5/24
[ OK ] Router 192.168.1.1 answers
[INFO] Router MAC: 02:00:00:00:00:01
[ OK ] Internet: 8.8.8.8 answers
[ OK ] Internet: 1.1.1.1 answers
[ OK ] DNS works (192.168.1.1)
[ OK ] Web works

RESULT: INTERNET WORKS on this cable
[INFO] Saved to logs/cables.csv
[INFO] Previous network profile restored
```

## With or without sudo

> [!TIP]
> **No admin password? You can still debug the network.** Clone the repo and run
> `./nosudo-debug.sh`. It needs `bash`, `ip` and `ping`, which most Linux
> systems include, so you can skip `install-tools.sh`.

### Without sudo

| Script | Purpose |
|---|---|
| `nosudo-debug.sh` | Report the link, address, gateway, routers and nearby devices |
| `netcheck.sh` | Test the cable for internet access |
| `cable-watch.sh` | Beep when the link goes up or down |
| `lan-scan.sh` | List devices with `nmap` |

```bash
./nosudo-debug.sh        # full report, about 10 seconds
./nosudo-debug.sh -q     # skip the search for other devices
./cable-watch.sh         # find your cable by unplugging it
./netcheck.sh -d         # get an address and test for internet
```

`netcheck.sh` needs `curl` and `dig`. Its `-d` option asks NetworkManager for a
temporary profile. Desktop sessions allow this in most setups; over SSH,
NetworkManager may refuse or ask for a password.

### With sudo

| Script | Purpose |
|---|---|
| `port-blink.sh` | Blink the LED of your port on the switch |
| `switch-id.sh` | Show the switch name and port (managed switches) |
| `dhcp-servers.sh` | List the DHCP servers on the cable |
| `lan-scan.sh` | List devices with MAC address and vendor |
| `install-tools.sh` | Install the packages with `apt`; calls `sudo` itself |

```bash
sudo ./switch-id.sh      # which switch and port am I on?
sudo ./dhcp-servers.sh   # is a second router handing out addresses?
sudo ./lan-scan.sh       # which devices are here?
```

The scripts pick the first wired card. To choose another, use
`-i eth1` with `netcheck.sh` and `nosudo-debug.sh`, or pass the name as the first argument to the other
scripts: `./cable-watch.sh eth1`. List your cards with `ip -br link`.

`port-blink.sh` cuts the link on your port for 3 seconds at a time.

## Testing a socket

| Option | Effect |
|---|---|
| `-d` | Request an address by DHCP, then restore your network profile |
| `-i IFACE` | Use this network card |
| `-l LABEL` | Append the result to `logs/cables.csv` under this name |
| `-h` | Show help |

Use `-d` for wall sockets. A laptop with a fixed address from another network
reports no internet on a good cable. The script sends its tests through the
wired card, so you can leave Wi-Fi on.

| Exit code | Result | Check next |
|:---:|---|---|
| 0 | Internet works | |
| 1 | No link | Cable, patch panel, power on the far device |
| 2 | No address | Connection between the switch and the router |
| 3 | No gateway | Run again with `-d`; look for a second DHCP server |
| 4 | Router reached, no internet | The router's WAN line |
| 5 | DNS or web problem | Login page, filter, DNS settings |
| 64 | Usage or setup error | The message on screen |

## Tracing a cable

1. Plug the laptop into a LAN port on the main router and run
   `./netcheck.sh -d`. If this fails, fix the router or its line first.
2. Repeat the test on the switch next to the router.
3. Go to the far end of the cable, plug in the laptop and run
   `./cable-watch.sh`. Ask a colleague to unplug cables at the switch one at a
   time. The laptop beeps when they pull yours.
4. Label both ends, then run `./netcheck.sh -d -l "Riser, floor 2"`.
5. Connect the cable to the floor switch and test each desk socket.

> [!WARNING]
> Use one cable between any two switches. A second one can create a loop and
> take the network down.

If you add a Wi-Fi router, set it to access point mode or connect its WAN port.
Two routers joined by their LAN ports can hand out conflicting addresses;
`sudo ./dhcp-servers.sh` lists both.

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
| Current state | `./nosudo-debug.sh -q` | `[ OK ]`, `[WARN]` and `[FAIL]` lines |
| Internet test | `./netcheck.sh -d -l "Desk 3"` | [Exit code](#testing-a-socket) |
| Nearby devices | `./nosudo-debug.sh` | IP and MAC list |
| Link changes | `timeout 120 ./cable-watch.sh` | Times of `link UP` and `link DOWN` |
| Past results | `cat logs/cables.csv` | One row per labelled test |

A script can branch on the exit code:

```bash
./netcheck.sh -d -l "Desk 3"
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

## Development

Install the tools with `sudo apt install make bats shellcheck`.

```bash
make lint   # ShellCheck
make test   # Bats test suite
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

Copyright 2027 Giovanni Balestrieri and contributors. Created for
[Pesco Innovation Hub](https://pescoinnovationhub.com).

This project uses the [GNU General Public License v3.0](LICENSE) or later. You
may use, change and sell it. If you distribute it, share the source under the
same license and keep the credits in [NOTICE](NOTICE).

## Permitted use

Run these scripts on networks you administer or have permission to test.
