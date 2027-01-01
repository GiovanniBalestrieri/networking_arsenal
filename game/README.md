# The game

Practise the course on a simulated network. You type Linux commands, complete
missions and pass levels. The network exists in memory only: the game opens no
connections to other machines and runs no system commands, so you can break it.

```bash
./play.sh                      # play in the terminal
./play.sh web                  # play in the browser, on this computer
./play.sh status               # current mission as JSON
./play.sh do "ip addr" --json  # run one line, for agents and scripts
```

It needs Python 3.10 or later and no other packages.

## Files

| Path | Content |
|---|---|
| `engine.py` | Simulated network, shell and mission logic; standard library only |
| `cli.py` | Terminal front end and local web server |
| `web/` | Browser front end, which runs the same `engine.py` through Pyodide |
| `levels/level-N.json` | Machines and missions of each level |
| `levels/it/level-N.json` | Italian texts of each level |

## Engine interface

`engine.py` performs no file, network or process access, so it runs in a browser.

```python
game = Game(levels, save=None, lang="en", texts=None)
                                # levels: parsed level files, in order
                                # texts: parsed translations, same order
game.input(line) -> str         # one typed line: a game word or a shell command
game.status() -> dict           # see below
game.state -> dict              # JSON-safe; pass it back as save to resume
game.level -> dict              # the parsed file of the current level
```

Game words: `help`, `mission`, `hint`, `answer <text>`, `map`, `level <number>`,
`reset`. Any other line goes to the simulated shell. `input` never raises for bad
user input. `state` stores the commands typed in the current level, and a resumed
game replays them.

`status()` returns:

```json
{
  "level": 1, "levels": 3, "level_title": "Your first network",
  "level_complete": false, "course_complete": false, "passed_levels": [],
  "hints_used": 0, "mistakes": 0,
  "machine": "laptop", "prompt": "student@laptop:~$ ",
  "mission": {"number": 1, "total": 8, "title": "...", "task": "...",
              "options": [], "needs_answer": true}
}
```

`mission` is `null` when the level is complete. Passing the last mission prints
`CONGRATS! LEVEL 1 PASSED` and names the next level. All levels are open from the
start.

## Simulated commands

| Group | Commands |
|---|---|
| Look | `ip addr`, `ip route`, `ip neigh`, `ip link` (with `-br`), `hostname`, `hostname -I`, `whoami`, `ss -tln`, `ss -tn` |
| Test | `ping [-c N]`, `traceroute`, `dig [+short]`, `curl [-i]`, `nmap <host>`, `nmap -p`, `nmap -sn <subnet>`, `nmap -sV` |
| Files | `pwd`, `ls [-l] [-a]`, `cd`, `mkdir [-p]`, `touch`, `cp`, `mv`, `rm`, `cat`, `echo`, `head`, `tail` |
| Text | `grep [-i -v -c -o -E]`, `sort [-n -r]`, `uniq [-c]`, `wc -l`, with `\|`, `>`, `>>`, `;` and `&&` |
| Remote | `ssh [user@]<host>`, `exit` |
| Server | `systemctl status\|start\|stop\|restart <unit>`, `journalctl -u <unit>` |
| Routes | `sudo ip route add <subnet> via <address>` |
| Load | `loadtest <host>`, `loadtest stop`: simulated overload |
| Arsenal | `nosudo-debug.sh`, `netcheck.sh`, `lan-scan.sh`, by name or full path |

`sudo` works as a prefix. Unknown commands print a short message that points to
`help`. Packets follow the addresses and routes of each machine in both
directions, so a missing route breaks a connection as it would in a real network.

## Languages

The game runs in English and Italian. Simulated commands answer in English, as on
most servers.

- Terminal: `--lang it`, else `$ARSENAL_LANG`, else the system language.
- Browser: the button in the header, else `?lang=it` in the address, else the
  browser's language. To embed the Italian game, use `/game/web/?lang=it`.

Progress does not depend on the language. To add one:

1. Copy `levels/it/` to `levels/<code>/` and translate the texts. Keep the
   missions and options in the same order. `accept_also` adds answers that
   learners may type in that language.
2. Add the messages to `MESSAGES` in `engine.py`, `TEXT` in `cli.py` and
   `TRANSLATIONS` in `web/app.js`.
3. Run `make test`, which plays every level in each language.

## Publish the browser version

Copy the `game/` folder to any static web server and open `web/`. The page needs
no build step and no server code. It downloads Pyodide from jsDelivr, its only
external request, and keeps progress in the browser.

To embed it in another site:

```html
<iframe src="/game/web/" title="Networking game" width="100%" height="800"></iframe>
```

If you add a `sandbox` attribute, include both `allow-scripts` and
`allow-same-origin`, so the page can load the engine and the levels.

Switching to another level restarts the current one. Passed levels stay passed.

## Level file

```json
{
  "number": 1,
  "title": "Your first network",
  "intro": "Text shown when the level starts",
  "outro": "Text shown when the level is passed",
  "lecture": "courses/level-1/README.md",
  "start": "laptop",
  "networks": {"lan": "192.168.1.0/24", "wan": "203.0.113.0/24"},
  "dns": {"desktop": "192.168.1.20", "learn.example": "203.0.113.80"},
  "hosts": {
    "laptop": {
      "label": "Laptop", "kind": "pc", "x": 940, "y": 85,
      "ifaces": [{"name": "eth0", "net": "lan", "ip": "192.168.1.10"}],
      "gateway": "192.168.1.1",
      "routes": [],
      "forward": false,
      "nat": false,
      "files": {"~/Downloads/index.html": "<h1>Hello</h1>\n"},
      "services": {
        "22": {"name": "ssh", "version": "OpenSSH 9.6", "unit": "ssh", "up": true,
               "listen": "0.0.0.0", "log": "text shown by journalctl"}
      }
    }
  },
  "links": [["router", "switch"], ["switch", "laptop"]],
  "missions": []
}
```

- `kind` is `pc`, `server`, `router`, `switch` or `internet`. A switch has no
  `ifaces` and appears on the map only.
- The map hides addresses until the level is passed.
- `x` and `y` place the machine on a map 1200 wide and 620 high.
- A third item, `"wifi"`, in a link draws it dotted.
- Each entry in `routes` is `{"to": "192.168.20.0/24", "via": "10.0.0.2"}`.
- `extra_ips` on an `internet` machine lists more addresses it answers for, such
  as `8.8.8.8`.
- Optional fields may be left out. `up` defaults to true and `listen` to
  `0.0.0.0`; a service on `127.0.0.1` refuses other machines.
- An `http` service has `"pages": {"/": {"status": 200, "body": "..."}}`. A page
  `{"proxy": "http://backend:8000/health"}` fetches from another machine and
  answers 502 when that fails.
- `loadtest` makes the `http` services of its target time out until it stops.
  SSH keeps working, and `ss -tn` on the target shows the connections.

## Mission

```json
{
  "title": "Find your address",
  "task": "Which IPv4 address does this laptop have?",
  "hint": "Run: ip addr",
  "explain": "Shown after success: why it works",
  "check": {"type": "answer", "accept": "192\\.168\\.1\\.10(/24)?"},
  "solution": ["ip addr", "answer 192.168.1.10"]
}
```

| Check | Passes when |
|---|---|
| `{"type": "answer", "accept": "<regex>"}` | The whole answer matches, ignoring case |
| `{"type": "choice", "options": ["...", "..."], "accept": "b"}` | The learner picks that letter |
| `{"type": "command", "line": "<regex>", "output": "<regex>", "host": "laptop"}` | One command matches both, typed on that machine; `host` is optional |
| `{"type": "session", "host": "desktop"}` | The learner is logged in on that machine |
| `{"type": "state", "host": "desktop", "dirs": [], "files": {"~/a.txt": "<regex>"}, "absent": [], "services": {"api": true}, "flooded": false}` | The listed conditions hold; each is optional |

The engine checks commands, sessions and state after each shell line. The tests
play each `solution` and require every mission to pass.
