# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
"""Simulated network, shell and missions of the learning game.

Standard library only, with no file, network, process or clock access, so the
same file runs in a terminal and in a browser through Pyodide. Every machine,
packet and file exists in memory.

    game = Game(levels, save=None, lang="en", texts=None)
    print(game.input("ip addr"))
    game.status(), game.state, game.level
"""

from __future__ import annotations

import fnmatch
import ipaddress
import posixpath
import re

SAVE_VERSION = 1
MAX_LINE = 2000          # characters in one typed line
MAX_HOPS = 30            # like the default TTL of traceroute
MAX_PINGS = 10
MAX_SESSIONS = 8         # nested ssh sessions
MAX_FILE = 100_000       # characters in one file
MAX_FILES = 500          # files on one machine
MAX_LOGGED = 2000        # commands kept in the save for replay
MAX_GREP_PATTERN = 200
MAX_GREP_INPUT = 200_000
MAX_SCAN_PREFIX = 16     # nmap -sn accepts /16 or smaller

HOME_USER = "student"
BASE_DIRS = ("/", "/dev", "/etc", "/home", "/root", "/tmp", "/var", "/var/log", "/var/www")
ARSENAL = ("nosudo-debug.sh", "netcheck.sh", "lan-scan.sh")
HARDWARE_SCRIPTS = ("cable-watch.sh", "dhcp-servers.sh", "port-blink.sh", "switch-id.sh",
                    "wifi-check.sh", "install-tools.sh")
GAME_WORDS = ("help", "mission", "hint", "answer", "map", "level", "reset")

# Commands that never change the world. Lines made only of these, without a
# redirection, are left out of the save because replay does not need them.
READ_ONLY = {
    "pwd", "ls", "cat", "echo", "head", "tail", "grep", "sort", "uniq", "wc", "hostname",
    "whoami", "ping", "traceroute", "dig", "nmap", "ss", "journalctl", "clear", "true",
    "false", "help", "man", "ip", *ARSENAL,
}

WELL_KNOWN = {22: "ssh", 23: "telnet", 25: "smtp", 53: "domain", 80: "http", 443: "https",
              3389: "ms-wbt-server", 8000: "http-alt", 8080: "http-proxy"}
REASONS = {200: "OK", 201: "Created", 204: "No Content", 301: "Moved Permanently",
           302: "Found", 304: "Not Modified", 400: "Bad Request", 401: "Unauthorized",
           403: "Forbidden", 404: "Not Found", 500: "Internal Server Error",
           502: "Bad Gateway", 503: "Service Unavailable", 504: "Gateway Timeout"}

HELP = """Game words:
  mission          show the current mission
  hint             show a hint for it
  answer TEXT      answer a question; for a choice, answer b
  map              list the machines and networks of this level
  level N          go to level N; level alone lists the levels
  reset            restart this level
  help             show this text

Shell commands, as on Linux:
  Look     ip addr, ip route, ip neigh, ip link (add -br), hostname [-I], whoami, ss -tln, ss -tn
  Test     ping [-c N], traceroute, dig [+short], curl [-i], nmap [-p PORTS] [-sn] [-sV]
  Files    pwd, ls [-l] [-a], cd, mkdir [-p], touch, cp, mv, rm, cat, echo, head, tail
  Text     grep [-i -v -c -o -E], sort [-n -r], uniq [-c], wc -l, with |, >, >>, ; and &&
  Remote   ssh [user@]HOST, exit
  Server   systemctl status|start|stop|restart UNIT, journalctl -u UNIT
  Routes   sudo ip route add SUBNET via ADDRESS
  Load     loadtest HOST, loadtest stop
  Arsenal  nosudo-debug.sh, netcheck.sh, lan-scan.sh

The network is simulated in memory. Nothing you type reaches a real machine."""


HELP_IT = """Parole del gioco:
  mission          mostra la missione attuale
  hint             mostra un suggerimento
  answer TESTO     risponde a una domanda; per una scelta, answer b
  map              elenca le macchine e le reti di questo livello
  level N          va al livello N; level da solo elenca i livelli
  reset            ricomincia questo livello
  help             mostra questo testo

Comandi della shell, come su Linux:
  Guarda   ip addr, ip route, ip neigh, ip link (anche con -br), hostname [-I], whoami, ss -tln, ss -tn
  Prova    ping [-c N], traceroute, dig [+short], curl [-i], nmap [-p PORTE] [-sn] [-sV]
  File     pwd, ls [-l] [-a], cd, mkdir [-p], touch, cp, mv, rm, cat, echo, head, tail
  Testo    grep [-i -v -c -o -E], sort [-n -r], uniq [-c], wc -l, con |, >, >>, ; e &&
  Remoto   ssh [utente@]HOST, exit
  Server   systemctl status|start|stop|restart SERVIZIO, journalctl -u SERVIZIO
  Rotte    sudo ip route add RETE via INDIRIZZO
  Carico   loadtest HOST, loadtest stop
  Arsenal  nosudo-debug.sh, netcheck.sh, lan-scan.sh

I comandi rispondono in inglese, come sulla maggior parte dei server.
La rete è simulata in memoria. Nulla di ciò che scrivi raggiunge una macchina vera."""

MESSAGES = {
    "en": {
        "crash": "The game could not run that line ({error}). Type help for the commands.",
        "level_head": "Level {n}: {title}",
        "help_line": "Type help for the commands.",
        "too_long": "That line is too long. The game reads up to {n} characters.",
        "complete": "Level {n} is complete. {next}",
        "mission": "Mission {n}/{total}: {title}",
        "answer_letter": "Answer with: answer LETTER",
        "answer_text": "Answer with: answer TEXT",
        "passed": "PASSED: mission {n}/{total}, {title}",
        "congrats": "CONGRATS! LEVEL {n} PASSED",
        "all_passed": "You passed every level of the course. Well done.",
        "next": "Next: level {n}, {title}. Type: level {n}",
        "still_open": "Level {n}, {title}, is not passed yet. Type: level {n}",
        "hint": "Hint: {text}",
        "no_hint": "Read the task again and try the commands in help.",
        "no_answer": "This mission passes through what you do in the shell, not through an answer. Type mission to read it again.",
        "empty_answer": "Type answer followed by your answer.",
        "empty_choice": "Type answer followed by a letter, for example: answer b",
        "wrong": "Not quite. Try again, or type hint.",
        "networks": "Networks:",
        "machines": "Machines:",
        "links": "Links:",
        "no_address": "no address",
        "hidden": "address hidden until you pass the level",
        "here": "  <- you are here",
        "levels": "Levels:",
        "mark_passed": "passed",
        "mark_open": "open",
        "current": "  <- current",
        "level_number": "Type: level NUMBER",
        "no_level": "There is no level {n}. Levels: {levels}.",
    },
    "it": {
        "crash": "Il gioco non è riuscito a eseguire questa riga ({error}). Scrivi help per i comandi.",
        "level_head": "Livello {n}: {title}",
        "help_line": "Scrivi help per i comandi.",
        "too_long": "La riga è troppo lunga. Il gioco legge fino a {n} caratteri.",
        "complete": "Il livello {n} è completo. {next}",
        "mission": "Missione {n}/{total}: {title}",
        "answer_letter": "Rispondi con: answer LETTERA",
        "answer_text": "Rispondi con: answer TESTO",
        "passed": "SUPERATA: missione {n}/{total}, {title}",
        "congrats": "COMPLIMENTI! LIVELLO {n} SUPERATO",
        "all_passed": "Hai superato tutti i livelli del corso. Ottimo lavoro.",
        "next": "Prossimo: livello {n}, {title}. Scrivi: level {n}",
        "still_open": "Il livello {n}, {title}, non è ancora superato. Scrivi: level {n}",
        "hint": "Suggerimento: {text}",
        "no_hint": "Rileggi la missione e prova i comandi elencati in help.",
        "no_answer": "Questa missione si supera con i comandi nella shell, non con una risposta. Scrivi mission per rileggerla.",
        "empty_answer": "Scrivi answer seguito dalla tua risposta.",
        "empty_choice": "Scrivi answer seguito da una lettera, per esempio: answer b",
        "wrong": "Non ancora. Riprova, oppure scrivi hint.",
        "networks": "Reti:",
        "machines": "Macchine:",
        "links": "Collegamenti:",
        "no_address": "nessun indirizzo",
        "hidden": "indirizzo nascosto finché non superi il livello",
        "here": "  <- sei qui",
        "levels": "Livelli:",
        "mark_passed": "superato",
        "mark_open": "aperto",
        "current": "  <- attuale",
        "level_number": "Scrivi: level NUMERO",
        "no_level": "Il livello {n} non esiste. Livelli: {levels}.",
    },
}


class ShellError(Exception):
    """A line the simulated shell cannot parse."""


def _ip(text):
    return ipaddress.IPv4Address(str(text).split("/")[0].strip())


def _plural(count, word, many=None):
    return f"{count} {word if count == 1 else (many or word + 's')}"


# ---------------------------------------------------------------- the world


class Iface:
    def __init__(self, spec, nets, host_number, number):
        self.name = str(spec.get("name") or f"eth{number}")
        self.net = str(spec.get("net", ""))
        self.ip = _ip(spec["ip"])
        if self.net in nets:
            self.network = nets[self.net]
        else:
            # Accept an inline network or a prefix on the address.
            text = self.net if "/" in self.net else str(spec["ip"])
            if "/" not in text:
                text += "/24"
            self.network = ipaddress.IPv4Network(text, strict=False)
            self.net = self.net or str(self.network)
        self.up = bool(spec.get("up", True))
        # Locally administered addresses, never a real vendor's.
        self.mac = f"02:00:00:00:{host_number % 256:02x}:{(number + 1) % 256:02x}"


def _parse_route(item):
    if isinstance(item, str):
        parts = item.split()
        if len(parts) < 3 or parts[1] != "via":
            raise ValueError(f"bad route {item!r}, expected 'SUBNET via ADDRESS'")
        dest, via = parts[0], parts[2]
    else:
        dest = next((item[k] for k in ("to", "dest", "net", "subnet", "network") if k in item), None)
        via = item.get("via") or item.get("gateway")
        if dest is None or via is None:
            raise ValueError(f"bad route {item!r}, expected to and via")
    dest = "0.0.0.0/0" if dest == "default" else dest
    return ipaddress.IPv4Network(dest, strict=False), _ip(via)


def _home(user):
    return "/root" if user == "root" else f"/home/{user}"


def _level_path(path):
    path = str(path)
    if path == "~" or path.startswith("~/"):
        path = _home(HOME_USER) + path[1:]
    elif not path.startswith("/"):
        path = _home(HOME_USER) + "/" + path
    return posixpath.normpath(path)


class Host:
    def __init__(self, name, spec, nets, number):
        self.name = name
        self.kind = spec.get("kind", "pc")
        self.label = spec.get("label", name)
        self.ifaces = [Iface(item, nets, number + 1, k) for k, item in enumerate(spec.get("ifaces") or [])]
        self.gateway = _ip(spec["gateway"]) if spec.get("gateway") else None
        self.routes = []
        for item in spec.get("routes") or []:
            dest, via = _parse_route(item)
            if dest.prefixlen == 0:
                self.gateway = via
            else:
                self.routes.append((dest, via))
        self.forward = bool(spec.get("forward", self.kind in ("router", "internet")))
        self.nat = bool(spec.get("nat", False))
        self.extra = [_ip(x) for x in spec.get("extra_ips") or []]
        self.dirs = set(BASE_DIRS) | {_home(HOME_USER)}
        self.files = {"/etc/hostname": name + "\n"}
        for path, text in (spec.get("files") or {}).items():
            self.put(_level_path(path), str(text))
        self.services = {}
        self.logs = {}
        for port, svc in (spec.get("services") or {}).items():
            s = dict(svc)
            s["name"] = str(s.get("name") or WELL_KNOWN.get(int(port), "unknown"))
            s["unit"] = str(s.get("unit") or s["name"])
            s["up"] = bool(s.get("up", True))
            s["listen"] = str(s.get("listen", "0.0.0.0"))
            s["state"] = "active" if s["up"] else "failed"
            self.services[int(port)] = s
            lines = str(s.get("log", "")).splitlines()
            self.logs.setdefault(s["unit"], []).extend(lines)

    def put(self, path, text):
        parent = posixpath.dirname(path)
        while parent not in self.dirs:
            self.dirs.add(parent)
            parent = posixpath.dirname(parent)
        self.files[path] = text

    def addresses(self):
        return [i.ip for i in self.ifaces if i.up] + self.extra

    def owns(self, ip):
        return ip.is_loopback or ip in self.addresses()

    def first_ip(self):
        found = self.addresses()
        return found[0] if found else ipaddress.IPv4Address("127.0.0.1")

    def units(self, unit):
        unit = unit[:-8] if unit.endswith(".service") else unit
        return [s for s in self.services.values() if s["unit"] == unit] or \
            [s for s in self.services.values() if s["name"] == unit]


class Trace:
    """Where a packet went. result is ok, no_route, unreachable, lost or ttl."""

    def __init__(self, src):
        self.src = src
        self.src_ip = src.first_ip()
        self.result = "lost"
        self.hops = []      # (host, address it was reached on, number of NATs before it)
        self.nats = []      # (router, outside address, inside address)
        self.dst_host = None

    @property
    def seen_ip(self):
        """Source address as the far end sees it, after NAT."""
        return self.nats[-1][1] if self.nats else self.src_ip


class World:
    def __init__(self, level):
        nets = {str(k): ipaddress.IPv4Network(v, strict=False) for k, v in (level.get("networks") or {}).items()}
        self.hosts = {}
        for number, (name, spec) in enumerate((level.get("hosts") or {}).items()):
            self.hosts[name] = Host(name, spec, nets, number)
        self.dns = {str(k).lower().rstrip("."): _ip(v) for k, v in (level.get("dns") or {}).items()}
        self.floods = {}        # target host name -> source address text

    def owner(self, ip):
        for host in self.hosts.values():
            if ip in host.addresses():
                return host
        return None

    def resolve(self, name):
        name = str(name).lower().rstrip(".")
        try:
            return ipaddress.IPv4Address(name)
        except ValueError:
            pass
        if name == "localhost":
            return ipaddress.IPv4Address("127.0.0.1")
        return self.dns.get(name)

    def reverse(self, ip):
        for name, value in self.dns.items():
            if value == ip:
                return name
        return None

    def neighbour(self, net, ip):
        for host in self.hosts.values():
            for iface in host.ifaces:
                if iface.up and iface.net == net and iface.ip == ip:
                    return host
        return None

    @staticmethod
    def next_hop(host, dst):
        """Connected networks first, then the most specific route, then the gateway."""
        for iface in host.ifaces:
            if iface.up and dst in iface.network:
                return iface, dst
        best = None
        for net, via in host.routes:
            if dst in net and (best is None or net.prefixlen > best[0].prefixlen):
                best = (net, via)
        via = best[1] if best else host.gateway
        if via is None:
            return None
        for iface in host.ifaces:
            if iface.up and via in iface.network:
                return iface, via
        return None

    def trace(self, src, dst, nat=True):
        t = Trace(src)
        if src.owns(dst):
            t.result, t.dst_host, t.src_ip = "ok", src, dst
            return t
        target = self.owner(dst)
        cur = src
        for _ in range(MAX_HOPS):
            hop = self.next_hop(cur, dst)
            if hop is None:
                t.result = "no_route" if cur is src else "lost"
                return t
            iface, via = hop
            if cur is src:
                t.src_ip = iface.ip
            nxt = self.neighbour(iface.net, via)
            if nxt is None:
                t.result = "unreachable" if cur is src else "lost"
                return t
            internet = (target is not None and target.kind == "internet") or nxt.kind == "internet"
            if nat and cur is not src and cur.nat and internet:
                t.nats.append((cur, iface.ip, t.seen_ip))
            t.hops.append((nxt, via, len(t.nats)))
            if nxt.owns(dst):
                t.result, t.dst_host = "ok", nxt
                return t
            if not nxt.forward:
                return t
            cur = nxt
        t.result = "ttl"
        return t

    def reply_ok(self, frm, t, nats=None):
        """Can frm answer the source of t? Each NAT router takes back its replies."""
        nats = t.nats if nats is None else nats
        cur = frm
        for router, outside, _inside in reversed(nats):
            back = self.trace(cur, outside, nat=False)
            if back.result != "ok" or back.dst_host is not router:
                return False
            cur = router
        back = self.trace(cur, t.src_ip, nat=False)
        return back.result == "ok" and back.dst_host is t.src

    def round_trip(self, src, dst):
        t = self.trace(src, dst)
        return t, t.result == "ok" and self.reply_ok(t.dst_host, t)

    def connect(self, src, dst, port):
        """Return (outcome, trace, service); outcome as a real TCP client sees it."""
        t = self.trace(src, dst)
        if t.result in ("no_route", "unreachable"):
            return t.result, t, None
        if t.result != "ok" or not self.reply_ok(t.dst_host, t):
            return "timeout", t, None
        svc = t.dst_host.services.get(port)
        if svc is None or not svc["up"]:
            return "refused", t, None
        listen = _ip(svc["listen"])
        if not listen.is_unspecified and listen != dst:
            return "refused", t, None
        return "ok", t, svc

    @staticmethod
    def is_http(svc):
        return "pages" in svc or svc["name"].lower().startswith("http")

    def http_get(self, src, url, depth=0):
        """Fetch a URL. Returns (error, status, body, service, host)."""
        m = re.match(r"^(?:(https?)://)?([^/:?#\s]+)(?::(\d*))?([^?#\s]*)", url, re.I)
        if not m:
            return "url", 0, "", None, url
        scheme, name, port, path = (m.group(1) or "http").lower(), m.group(2), m.group(3), m.group(4) or "/"
        if port is not None and (not port or int(port) > 65535):
            return "port", 0, "", None, name
        port = int(port) if port else (443 if scheme == "https" else 80)
        ip = self.resolve(name)
        if ip is None:
            return "resolve", 0, "", None, name
        outcome, t, svc = self.connect(src, ip, port)
        if outcome != "ok":
            return outcome, 0, "", None, name
        host = t.dst_host
        if not self.is_http(svc):
            return "not_http", 0, "", svc, name
        if host.name in self.floods:
            return "stall", 0, "", svc, name
        page, rest = self._find_page(svc.get("pages") or {}, path)
        if page is None:
            return "", 404, "<h1>404 Not Found</h1>\n", svc, name
        if "proxy" in page:
            if depth >= 4:
                return "", 502, "<h1>502 Bad Gateway</h1>\n", svc, name
            err, status, body, _s, _h = self.http_get(host, str(page["proxy"]) + rest, depth + 1)
            if err:
                return "", 502, "<h1>502 Bad Gateway</h1>\n", svc, name
            return "", status, body, svc, name
        return "", int(page.get("status", 200)), str(page.get("body", "")), svc, name

    @staticmethod
    def _find_page(pages, path):
        if path in pages:
            return pages[path], ""
        # A proxy page ending in / also passes the rest of the path, as nginx does.
        for key in sorted(pages, key=len, reverse=True):
            if key.endswith("/") and key != "/" and path.startswith(key) and "proxy" in pages[key]:
                return pages[key], path[len(key):]
        return None, ""


# ---------------------------------------------------------------- shell parsing

OPERATORS = ("2>&1", "2>>", "&&", "||", ">>", "2>", ";", "|", ">", "<", "&")
VAR = "\x00"       # marks an unquoted or double-quoted $
TILDE = "\x01"     # marks an unquoted ~ at the start of a word


def tokenize(line):
    """Split a line into ("w", text, glob) words and ("op", text) operators."""
    tokens, buf, glob, started = [], [], False, False
    i, n = 0, len(line)

    def flush():
        nonlocal buf, glob, started
        if started:
            tokens.append(("w", "".join(buf), glob))
        buf, glob, started = [], False, False

    while i < n:
        c = line[i]
        if c in " \t":
            flush()
            i += 1
        elif c == "#" and not started:
            break
        elif c in "&|;<>" or (c == "2" and not started and line.startswith("2>", i)):
            op = next(o for o in OPERATORS if line.startswith(o, i))
            flush()
            tokens.append(("op", op))
            i += len(op)
        elif c == "'":
            end = line.find("'", i + 1)
            if end < 0:
                raise ShellError("bash: unexpected end of line: missing closing '")
            buf.append(line[i + 1:end])
            started = True
            i = end + 1
        elif c == '"':
            i += 1
            while True:
                if i >= n:
                    raise ShellError('bash: unexpected end of line: missing closing "')
                c = line[i]
                if c == '"':
                    break
                if c == "\\" and i + 1 < n and line[i + 1] in '"\\$`':
                    buf.append(line[i + 1])
                    i += 2
                    continue
                buf.append(VAR if c == "$" else c)
                i += 1
            started = True
            i += 1
        elif c == "\\":
            buf.append(line[i + 1] if i + 1 < n else "\\")
            started = True
            i += 2
        else:
            if c == "$":
                c = VAR
            elif c == "~" and not started:
                c = TILDE
            elif c in "*?[":
                glob = True
            buf.append(c)
            started = True
            i += 1
    flush()
    return tokens


class Command:
    def __init__(self):
        self.argv = []      # (text, glob)
        self.redirs = []    # (operator, target text or None)

    def empty(self):
        return not self.argv and not self.redirs


def parse(line):
    """Return [(connector, [Command, ...]), ...]; connector is None, ;, && or ||."""
    seq, pipe, cmd, conn, pending = [], [], Command(), None, None
    for kind, text, *rest in tokenize(line):
        if kind == "w":
            if pending:
                cmd.redirs.append((pending, text))
                pending = None
            else:
                cmd.argv.append((text, rest[0]))
            continue
        if pending:
            raise ShellError(f"bash: syntax error near unexpected token `{text}'")
        if text in (">", ">>", "<", "2>", "2>>"):
            pending = text
        elif text == "2>&1":
            cmd.redirs.append((text, None))
        elif text == "&":
            raise ShellError("bash: background jobs (&) are not part of the game")
        elif text == "|":
            if cmd.empty():
                raise ShellError("bash: syntax error near unexpected token `|'")
            pipe.append(cmd)
            cmd = Command()
        else:
            if cmd.empty():
                raise ShellError(f"bash: syntax error near unexpected token `{text}'")
            seq.append((conn, pipe + [cmd]))
            pipe, cmd, conn = [], Command(), text
    if pending or (cmd.empty() and (pipe or conn in ("&&", "||"))):
        raise ShellError("bash: syntax error near unexpected token `newline'")
    if not cmd.empty():
        seq.append((conn, pipe + [cmd]))
    return seq


def command_names(seq):
    names = []
    for _conn, pipe in seq:
        for cmd in pipe:
            words = [w for w, _g in cmd.argv]
            while words and words[0] == "sudo":
                words = words[1:]
            if words:
                name = posixpath.basename(words[0])
                # ip only changes the world when it edits routes.
                if name == "ip" and set(words) & {"add", "del", "delete", "replace", "change"}:
                    name = "ip route change"
                names.append(name)
    return names


def safe_regex(pattern, flags=0):
    """Compile a learner's pattern, refusing the shapes that can take forever."""
    if len(pattern) > MAX_GREP_PATTERN:
        raise ValueError("pattern too long")
    # A repeated group that itself repeats or alternates, such as (a+)+ or (a|a)*.
    if re.search(r"\((?:[^()\\]|\\.)*[+*}|](?:[^()\\]|\\.)*\)\s*[+*{]", pattern):
        raise ValueError("pattern too complex")
    return re.compile(pattern, flags)


def basic_to_python(pattern):
    """grep without -E: + ? | ( ) { } are literal unless escaped."""
    out, i = [], 0
    while i < len(pattern):
        c = pattern[i]
        if c == "\\" and i + 1 < len(pattern):
            d = pattern[i + 1]
            out.append(d if d in "+?|(){}" else "\\" + d)
            i += 2
            continue
        out.append("\\" + c if c in "+?|(){}" else c)
        i += 1
    return "".join(out)


def split_flags(args, with_value=()):
    """Split -abc style options. Returns (set of flags, {flag: value}, operands)."""
    flags, values, rest = set(), {}, []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--":
            rest.extend(args[i + 1:])
            break
        if a.startswith("--") and len(a) > 2:
            name, _, val = a[2:].partition("=")
            if name in with_value and not val and i + 1 < len(args):
                i += 1
                val = args[i]
            flags.add("--" + name)
            values["--" + name] = val
        elif a.startswith("-") and len(a) > 1 and not a[1:].isdigit():
            j = 1
            while j < len(a):
                f = a[j]
                if f in with_value:
                    val = a[j + 1:]
                    if not val and i + 1 < len(args):
                        i += 1
                        val = args[i]
                    values[f] = val
                    flags.add(f)
                    break
                flags.add(f)
                j += 1
        else:
            rest.append(a)
        i += 1
    return flags, values, rest


def _count(text, default):
    try:
        return int(text)
    except (TypeError, ValueError):
        return default


# ---------------------------------------------------------------- the shell


class Shell:
    def __init__(self, world, start, user=HOME_USER):
        self.world = world
        host = world.hosts[start]
        host.dirs.add(_home(user))
        self.sessions = [{"host": start, "user": user, "cwd": _home(user), "oldpwd": _home(user),
                          "peer": None}]
        self.last_code = 0

    # ---- session helpers

    @property
    def sess(self):
        return self.sessions[-1]

    @property
    def host(self):
        return self.world.hosts[self.sess["host"]]

    def prompt(self):
        s = self.sess
        home = _home(s["user"])
        cwd = s["cwd"]
        if cwd == home or cwd.startswith(home + "/"):
            cwd = "~" + cwd[len(home):]
        return f"{s['user']}@{s['host']}:{cwd}{'#' if s['user'] == 'root' else '$'} "

    def abspath(self, path):
        s = self.sess
        if path == "~" or path.startswith("~/"):
            path = _home(s["user"]) + path[1:]
        elif path.startswith("~"):
            user, _, rest = path[1:].partition("/")
            path = _home(user) + ("/" + rest if rest else "")
        if not path.startswith("/"):
            path = s["cwd"] + "/" + path
        path = posixpath.normpath(path)
        return "/" + path.lstrip("/")

    # ---- running a line

    def run(self, line, tty=True):
        """Run one shell line. Returns the text to show."""
        seq = parse(line)
        shown = []
        for conn, pipe in seq:
            if (conn == "&&" and self.last_code != 0) or (conn == "||" and self.last_code == 0):
                continue
            text, self.last_code = self.run_pipeline(pipe, tty)
            shown.append(text)
        return "".join(shown)

    def run_pipeline(self, pipe, tty):
        stdin, errors, out, code = None, [], "", 0
        for k, cmd in enumerate(pipe):
            last = k == len(pipe) - 1
            out, err, code = self.run_command(cmd, stdin, tty and last)
            errors.append(err)
            stdin = out
        return "".join(errors) + out, code

    def expand(self, word):
        text, glob = word
        s = self.sess

        def home_of(m):
            return _home(m.group(1) or s["user"])

        text = re.sub(TILDE + r"([a-z_][a-z0-9_-]*)?", home_of, text)
        values = {"HOME": _home(s["user"]), "USER": s["user"], "PWD": s["cwd"],
                  "HOSTNAME": s["host"], "?": str(self.last_code), "SHELL": "/bin/bash"}
        text = re.sub(VAR + r"\{?([A-Za-z_][A-Za-z0-9_]*|\?)\}?",
                      lambda m: values.get(m.group(1), ""), text)
        text = text.replace(VAR, "$")
        if glob:
            found = self.glob(text)
            if found:
                return found
        return [text]

    def glob(self, pattern):
        """Expand wildcards in the last part of a path, as bash does."""
        base, slash, name = pattern.rpartition("/")
        if any(c in base for c in "*?["):
            return []
        folder = self.abspath(base or "/") if slash else self.sess["cwd"]
        names = [n for n in self.listdir(folder) if fnmatch.fnmatchcase(n, name)
                 and (name.startswith(".") or not n.startswith("."))]
        return [base + slash + n for n in names]

    def run_command(self, cmd, stdin, tty):
        argv = []
        for word in cmd.argv:
            argv.extend(self.expand(word))
        out, err, code = "", "", 0
        for op, target in cmd.redirs:
            if op == "<":
                text, problem = self.read_file(self.expand((target, False))[0])
                if problem:
                    return "", f"bash: {target}: {problem}\n", 1
                stdin = text
        if argv:
            out, err, code = self.call(argv, stdin, tty and not any(op in (">", ">>") for op, _ in cmd.redirs))
        for op, target in cmd.redirs:
            if op == "2>&1":
                out, err = err + out, ""
        for op, target in cmd.redirs:
            if op in (">", ">>", "2>", "2>>"):
                words = self.expand((target, False))
                if len(words) != 1 or not words[0]:
                    return "", f"bash: {target}: ambiguous redirect\n", 1
                text = err if op.startswith("2") else out
                problem = self.write_file(words[0], text, append=op.endswith(">>"))
                if problem:
                    return "", err + f"bash: {words[0]}: {problem}\n", 1
                if op.startswith("2"):
                    err = ""
                else:
                    out = ""
        return out, err, code

    def call(self, argv, stdin, tty, root=False):
        name = argv[0]
        if name == "sudo":
            return self.c_sudo(argv[1:], stdin, tty)
        base = posixpath.basename(name)
        if base in ("bash", "sh") and len(argv) > 1 and posixpath.basename(argv[1]) in ARSENAL:
            argv, base = argv[1:], posixpath.basename(argv[1])
        if base in ARSENAL:
            fn = getattr(self, "s_" + base[:-3].replace("-", "_"))
            return fn(argv[1:], root or self.sess["user"] == "root")
        if base in HARDWARE_SCRIPTS:
            return "", (f"{base} needs real hardware, so the game does not simulate it. "
                        "Try nosudo-debug.sh, netcheck.sh or lan-scan.sh.\n"), 1
        fn = getattr(self, "c_" + name.replace("-", "_"), None) if re.fullmatch(r"[a-z][a-z0-9-]*", name) else None
        if fn is None:
            return "", f"{name}: command not found. Type help for the commands of the game.\n", 127
        return fn(argv[1:], stdin, tty, root or self.sess["user"] == "root")

    def c_sudo(self, args, stdin, tty):
        while args and args[0].startswith("-") and args[0] in ("-E", "-n", "-H", "-k"):
            args = args[1:]
        if not args:
            return "", "usage: sudo COMMAND\n", 1
        if args[0] in ("-i", "-s", "su", "bash", "sh", "-u"):
            return "", "The game runs sudo for one command at a time. Put sudo before each command.\n", 1
        return self.call(args, stdin, tty, root=True)

    # ---- files

    def is_dir(self, path):
        return path in self.host.dirs

    def listdir(self, folder):
        prefix = folder.rstrip("/") + "/"
        names = set()
        for path in list(self.host.files) + list(self.host.dirs):
            if path.startswith(prefix) and path != prefix and "/" not in path[len(prefix):]:
                names.add(path[len(prefix):])
        return sorted(names)

    def read_file(self, path):
        full = self.abspath(path)
        if full == "/dev/null":
            return "", None
        if full in self.host.files:
            return self.host.files[full], None
        if full in self.host.dirs:
            return "", "Is a directory"
        return "", "No such file or directory"

    def write_file(self, path, text, append=False):
        full = self.abspath(path)
        host = self.host
        if full == "/dev/null":
            return None
        if full in host.dirs:
            return "Is a directory"
        if posixpath.dirname(full) not in host.dirs:
            return "No such file or directory"
        if full not in host.files and len(host.files) >= MAX_FILES:
            return "No space left on device"
        new = (host.files.get(full, "") if append else "") + text
        if len(new) > MAX_FILE:
            return "File too large"
        host.files[full] = new
        return None

    # ---- general commands

    def c_pwd(self, args, stdin, tty, root):
        return self.sess["cwd"] + "\n", "", 0

    def c_whoami(self, args, stdin, tty, root):
        return ("root" if root else self.sess["user"]) + "\n", "", 0

    def c_hostname(self, args, stdin, tty, root):
        if "-I" in args or "-i" in args:
            ips = [str(i.ip) for i in self.host.ifaces if i.up]
            return " ".join(ips) + " \n", "", 0
        if args:
            return "", "hostname: the game keeps the names of its machines\n", 1
        return self.host.name + "\n", "", 0

    def c_echo(self, args, stdin, tty, root):
        newline, escapes = True, False
        while args and args[0] in ("-n", "-e", "-ne", "-en"):
            newline = newline and "n" not in args[0]
            escapes = escapes or "e" in args[0]
            args = args[1:]
        text = " ".join(args)
        if escapes:
            text = text.replace("\\n", "\n").replace("\\t", "\t")
        return text + ("\n" if newline else ""), "", 0

    def c_clear(self, args, stdin, tty, root):
        return "", "", 0

    def c_true(self, args, stdin, tty, root):
        return "", "", 0

    def c_false(self, args, stdin, tty, root):
        return "", "", 1

    def c_help(self, args, stdin, tty, root):
        return HELP + "\n", "", 0

    def c_man(self, args, stdin, tty, root):
        return "", "man: the game has no manual pages. Type help for its commands.\n", 1

    def c_nano(self, args, stdin, tty, root):
        return "", "Editors are not part of the game. Write files with echo and >.\n", 1

    c_vi = c_vim = c_nano

    def c_cd(self, args, stdin, tty, root):
        s = self.sess
        if len(args) > 1:
            return "", "bash: cd: too many arguments\n", 1
        target = args[0] if args else "~"
        if target == "-":
            target = s["oldpwd"]
        full = self.abspath(target)
        if full in self.host.files:
            return "", f"bash: cd: {target}: Not a directory\n", 1
        if full not in self.host.dirs:
            return "", f"bash: cd: {target}: No such file or directory\n", 1
        s["oldpwd"], s["cwd"] = s["cwd"], full
        return (full + "\n" if args and args[0] == "-" else ""), "", 0

    def c_ls(self, args, stdin, tty, root):
        flags, _v, paths = split_flags(args)
        show_all, long = "a" in flags or "A" in flags, "l" in flags
        out, err, code = [], [], 0
        paths = paths or ["."]
        lone_files = []
        folders = []
        for p in paths:
            full = self.abspath(p)
            if full in self.host.files:
                lone_files.append((p, full))
            elif full in self.host.dirs:
                folders.append((p, full))
            else:
                err.append(f"ls: cannot access '{p}': No such file or directory\n")
                code = 2
        if lone_files:
            out.append(self._ls_block([(p, f) for p, f in lone_files], long, tty, total=False))
        for k, (p, full) in enumerate(folders):
            names = [n for n in self.listdir(full) if show_all or not n.startswith(".")]
            if "a" in flags:
                names = [".", ".."] + names
            entries = [(n, posixpath.normpath(full + "/" + n)) for n in names]
            header = f"{p}:\n" if len(paths) > 1 else ""
            sep = "\n" if (k or lone_files) and header else ""
            out.append(sep + header + self._ls_block(entries, long, tty, total=True))
        return "".join(out), "".join(err), code

    def _ls_block(self, entries, long, tty, total):
        if not entries:
            return "total 0\n" if long and total else ""
        if not long:
            names = [n for n, _f in entries]
            return ("  ".join(names) if tty else "\n".join(names)) + "\n"
        lines = [f"total {4 * len(entries)}"] if total else []
        user = self.sess["user"]
        for name, full in entries:
            if full in self.host.dirs:
                lines.append(f"drwxr-xr-x 2 {user} {user} 4096 Jan  1 10:00 {name}")
            else:
                size = len(self.host.files.get(full, "").encode())
                lines.append(f"-rw-r--r-- 1 {user} {user} {size:>4} Jan  1 10:00 {name}")
        return "\n".join(lines) + "\n"

    def c_mkdir(self, args, stdin, tty, root):
        flags, _v, paths = split_flags(args)
        if not paths:
            return "", "mkdir: missing operand\n", 1
        err, code = [], 0
        for p in paths:
            full = self.abspath(p)
            if full in self.host.dirs or full in self.host.files:
                if "p" not in flags or full in self.host.files:
                    err.append(f"mkdir: cannot create directory '{p}': File exists\n")
                    code = 1
                continue
            parent = posixpath.dirname(full)
            if parent not in self.host.dirs and "p" not in flags:
                err.append(f"mkdir: cannot create directory '{p}': No such file or directory\n")
                code = 1
                continue
            chain = []
            while full not in self.host.dirs:
                if full in self.host.files:
                    err.append(f"mkdir: cannot create directory '{p}': Not a directory\n")
                    code = 1
                    chain = []
                    break
                chain.append(full)
                full = posixpath.dirname(full)
            self.host.dirs.update(chain)
        return "", "".join(err), code

    def c_rmdir(self, args, stdin, tty, root):
        err, code = [], 0
        for p in args:
            full = self.abspath(p)
            if full not in self.host.dirs:
                err.append(f"rmdir: failed to remove '{p}': No such file or directory\n")
            elif self.listdir(full):
                err.append(f"rmdir: failed to remove '{p}': Directory not empty\n")
            elif full in BASE_DIRS or full == self.sess["cwd"]:
                err.append(f"rmdir: failed to remove '{p}': Device or resource busy\n")
            else:
                self.host.dirs.discard(full)
                continue
            code = 1
        return "", "".join(err), code

    def c_touch(self, args, stdin, tty, root):
        if not args:
            return "", "touch: missing file operand\n", 1
        err = []
        for p in (a for a in args if not a.startswith("-")):
            full = self.abspath(p)
            if full in self.host.files or full in self.host.dirs:
                continue
            problem = self.write_file(p, "")
            if problem:
                err.append(f"touch: cannot touch '{p}': {problem}\n")
        return "", "".join(err), 1 if err else 0

    def _tree(self, full):
        """Files and folders inside full, with full itself."""
        prefix = full.rstrip("/") + "/"
        files = [f for f in self.host.files if f.startswith(prefix)]
        dirs = [d for d in self.host.dirs if d.startswith(prefix)]
        return files, dirs

    def _copy(self, args, move):
        name = "mv" if move else "cp"
        flags, _v, paths = split_flags(args)
        recursive = move or bool(flags & {"r", "R", "a"})
        if len(paths) < 2:
            return "", f"{name}: missing destination file operand\n", 1
        *sources, dest = paths
        dest_full = self.abspath(dest)
        into = dest_full in self.host.dirs
        if len(sources) > 1 and not into:
            return "", f"{name}: target '{dest}' is not a directory\n", 1
        err = []
        for src in sources:
            problem = self._copy_one(name, src, dest, dest_full, into, recursive, move)
            if problem:
                err.append(problem)
        return "", "".join(err), 1 if err else 0

    def _copy_one(self, name, src, dest, dest_full, into, recursive, move):
        host = self.host
        full = self.abspath(src)
        target = posixpath.normpath(dest_full + "/" + posixpath.basename(full)) if into else dest_full
        if full not in host.files and full not in host.dirs:
            return f"{name}: cannot stat '{src}': No such file or directory\n"
        if target == full:
            return f"{name}: '{src}' and '{dest}' are the same file\n"
        if posixpath.dirname(target) not in host.dirs:
            return f"{name}: cannot create '{dest}': No such file or directory\n"
        if full in host.files:
            if target in host.dirs:
                return f"{name}: cannot overwrite directory '{dest}' with non-directory\n"
            if target not in host.files and len(host.files) >= MAX_FILES:
                return f"{name}: cannot create '{dest}': No space left on device\n"
            host.files[target] = host.files[full]
            if move:
                del host.files[full]
            return None
        if not recursive:
            return f"{name}: -r not specified; omitting directory '{src}'\n"
        if target.startswith(full + "/") or full in BASE_DIRS:
            return f"{name}: cannot {'move' if move else 'copy'} '{src}' into itself or a system folder\n"
        if target in host.files:
            return f"{name}: cannot overwrite non-directory '{dest}' with directory\n"
        files, dirs = self._tree(full)
        if len(host.files) + (0 if move else len(files)) > MAX_FILES:
            return f"{name}: cannot create '{dest}': No space left on device\n"
        host.dirs.add(target)
        for d in dirs:
            host.dirs.add(target + d[len(full):])
        for f in files:
            host.files[target + f[len(full):]] = host.files[f]
        if move:
            self._remove_tree(full)
        return None

    def _remove_tree(self, full):
        files, dirs = self._tree(full)
        for f in files:
            del self.host.files[f]
        for d in dirs:
            self.host.dirs.discard(d)
        self.host.dirs.discard(full)
        for s in self.sessions:
            if s["host"] == self.host.name and (s["cwd"] == full or s["cwd"].startswith(full + "/")):
                s["cwd"] = posixpath.dirname(full)

    def c_cp(self, args, stdin, tty, root):
        return self._copy(args, move=False)

    def c_mv(self, args, stdin, tty, root):
        return self._copy(args, move=True)

    def c_rm(self, args, stdin, tty, root):
        flags, _v, paths = split_flags(args)
        recursive, force = bool(flags & {"r", "R"}), "f" in flags
        if not paths:
            return "", ("" if force else "rm: missing operand\n"), 0 if force else 1
        err = []
        for p in paths:
            full = self.abspath(p)
            if full in self.host.files:
                del self.host.files[full]
            elif full in self.host.dirs:
                if not recursive:
                    err.append(f"rm: cannot remove '{p}': Is a directory\n")
                elif full in BASE_DIRS or full == _home(self.sess["user"]):
                    err.append(f"rm: refusing to remove '{p}': the game keeps system and home folders\n")
                else:
                    self._remove_tree(full)
            elif not force:
                err.append(f"rm: cannot remove '{p}': No such file or directory\n")
        return "", "".join(err), 1 if err else 0

    def _inputs(self, name, paths, stdin):
        """Yield (label, text, error) for each file, or for stdin when there are none."""
        if not paths:
            yield None, stdin or "", None
            return
        for p in paths:
            if p == "-":
                yield p, stdin or "", None
                continue
            text, problem = self.read_file(p)
            yield p, text, (f"{name}: {p}: {problem}\n" if problem else None)

    def c_cat(self, args, stdin, tty, root):
        flags, _v, paths = split_flags(args)
        out, err = [], []
        for _label, text, problem in self._inputs("cat", paths, stdin):
            if problem:
                err.append(problem)
            else:
                out.append(text)
        text = "".join(out)
        if "n" in flags:
            text = "".join(f"{k:>6}\t{line}\n" for k, line in enumerate(text.splitlines(), 1))
        return text, "".join(err), 1 if err else 0

    def _head_tail(self, name, args, stdin):
        count = 10
        rest = []
        i = 0
        while i < len(args):
            a = args[i]
            if a == "-n" and i + 1 < len(args):
                count = _count(args[i + 1].lstrip("+-"), None)
                i += 1
            elif a.startswith("-n"):
                count = _count(a[2:].lstrip("+-"), None)
            elif re.fullmatch(r"-\d+", a):
                count = int(a[1:])
            elif a in ("-f", "-F"):
                return "", f"{name}: -f waits for new lines, which the game does not simulate\n", 1
            elif a.startswith("-"):
                return "", f"{name}: invalid option -- '{a[1:]}'\n", 1
            else:
                rest.append(a)
            i += 1
        if count is None:
            return "", f"{name}: invalid number of lines\n", 1
        out, err = [], []
        sources = list(self._inputs(name, rest, stdin))
        for label, text, problem in sources:
            if problem:
                err.append(problem.replace(f"{name}: {label}:", f"{name}: cannot open '{label}' for reading:"))
                continue
            lines = text.splitlines(True)
            part = lines[:count] if name == "head" else (lines[-count:] if count else [])
            if len(sources) > 1:
                out.append(f"{'' if not out else chr(10)}==> {label} <==\n")
            out.append("".join(part))
        return "".join(out), "".join(err), 1 if err else 0

    def c_head(self, args, stdin, tty, root):
        return self._head_tail("head", args, stdin)

    def c_tail(self, args, stdin, tty, root):
        return self._head_tail("tail", args, stdin)

    def c_grep(self, args, stdin, tty, root):
        flags, values, rest = split_flags(args, with_value=("e",))
        unknown = flags - set("ivcoEnFwhHe") - {"--color", "--colour"}
        if unknown:
            return "", f"grep: invalid option -- '{sorted(unknown)[0].lstrip('-')}'\n", 2
        if "e" in values:
            pattern = values["e"]
        elif rest:
            pattern, rest = rest[0], rest[1:]
        else:
            return "", "Usage: grep [OPTION]... PATTERN [FILE]...\n", 2
        if "F" in flags:
            pattern = re.escape(pattern)
        elif "E" not in flags:
            pattern = basic_to_python(pattern)
        if "w" in flags:
            pattern = rf"\b(?:{pattern})\b"
        try:
            rx = safe_regex(pattern, re.I if "i" in flags else 0)
        except (ValueError, re.error) as exc:
            reason = exc.args[0] if isinstance(exc, ValueError) else "invalid regular expression"
            return "", f"grep: {reason}\n", 2
        out, err, matched = [], [], False
        many = len(rest) > 1
        for label, text, problem in self._inputs("grep", rest, stdin):
            if problem:
                err.append(problem)
                continue
            if len(text) > MAX_GREP_INPUT:
                err.append(f"grep: {label or '(standard input)'}: input too large for the game\n")
                continue
            lines = self._grep_lines(rx, text, flags)
            matched = matched or bool(lines)
            tag = f"{label}:" if many and "h" not in flags else ""
            if "c" in flags:
                out.append(f"{tag}{len(lines)}\n")
            else:
                out.extend(f"{tag}{line}\n" for line in lines)
        code = 2 if err and not matched else (0 if matched else 1)
        return "".join(out), "".join(err), code

    @staticmethod
    def _grep_lines(rx, text, flags):
        found = []
        for number, line in enumerate(text.splitlines(), 1):
            hit = rx.search(line) is not None
            if hit == ("v" in flags):
                continue
            prefix = f"{number}:" if "n" in flags else ""
            if "o" in flags and "v" not in flags and "c" not in flags:
                found.extend(prefix + m.group(0) for m in rx.finditer(line) if m.group(0))
            else:
                found.append(prefix + line)
        return found

    def _lines_of(self, name, paths, stdin):
        lines, err = [], []
        for _label, text, problem in self._inputs(name, paths, stdin):
            if problem:
                err.append(problem)
            else:
                lines.extend(text.splitlines())
        return lines, "".join(err)

    def c_sort(self, args, stdin, tty, root):
        flags, _v, paths = split_flags(args)
        if flags - set("nruf"):
            return "", f"sort: invalid option -- '{sorted(flags - set('nruf'))[0].lstrip('-')}'\n", 2
        lines, err = self._lines_of("sort", paths, stdin)

        def number(line):
            m = re.match(r"\s*(-?\d+(?:\.\d+)?)", line)
            return float(m.group(1)) if m else 0.0

        if "n" in flags:
            lines.sort(key=lambda s: (number(s), s))
        else:
            lines.sort(key=(lambda s: s.lower()) if "f" in flags else None)
        if "r" in flags:
            lines.reverse()
        if "u" in flags:
            lines = list(dict.fromkeys(lines))
        return "".join(line + "\n" for line in lines), err, 2 if err else 0

    def c_uniq(self, args, stdin, tty, root):
        flags, _v, paths = split_flags(args)
        lines, err = self._lines_of("uniq", paths[:1], stdin)
        groups = []
        for line in lines:
            if groups and groups[-1][1] == line:
                groups[-1][0] += 1
            else:
                groups.append([1, line])
        if "d" in flags:
            groups = [g for g in groups if g[0] > 1]
        if "u" in flags:
            groups = [g for g in groups if g[0] == 1]
        if "c" in flags:
            out = "".join(f"{n:>7} {line}\n" for n, line in groups)
        else:
            out = "".join(line + "\n" for _n, line in groups)
        return out, err, 1 if err else 0

    def c_wc(self, args, stdin, tty, root):
        flags, _v, paths = split_flags(args)
        chosen = [f for f in "lwc" if f in flags] or ["l", "w", "c"]
        rows, err = [], []
        for label, text, problem in self._inputs("wc", paths, stdin):
            if problem:
                err.append(problem)
                continue
            counts = {"l": text.count("\n"), "w": len(text.split()), "c": len(text.encode())}
            rows.append((label, [counts[f] for f in chosen]))
        out = []
        for label, nums in rows:
            width = 1 if len(chosen) == 1 and label is None else 7
            cells = " ".join(f"{n:>{width}}" for n in nums)
            out.append(cells + (f" {label}" if label else "") + "\n")
        return "".join(out), "".join(err), 1 if err else 0

    # ---- network: look

    def c_ip(self, args, stdin, tty, root):
        opts = {a for a in args if a.startswith("-")}
        words = [a for a in args if not a.startswith("-")]
        brief = bool(opts & {"-br", "-brief", "--brief"})
        if opts & {"-6"}:
            return "", "", 0
        obj = words[0] if words else ""
        rest = words[1:]
        if "address".startswith(obj) and obj:
            return self._ip_addr(rest, brief)
        if "route".startswith(obj) and obj:
            return self._ip_route(rest, root)
        if obj and ("neighbour".startswith(obj) or "neighbor".startswith(obj)):
            return self._ip_neigh()
        if "link".startswith(obj) and obj:
            return self._ip_link(rest, brief)
        return "", "Usage: ip [ -br ] { addr | route | neigh | link }\n", 1

    def _iface_filter(self, rest):
        """Return (cards to show, show lo, error) for ip addr/link [show] [dev] NAME."""
        words = [w for w in rest if w not in ("show", "list", "dev")]
        if not words:
            return self.host.ifaces, True, ""
        if words[0] == "lo":
            return [], True, ""
        ifaces = [i for i in self.host.ifaces if i.name == words[0]]
        if not ifaces:
            return None, False, f'Device "{words[0]}" does not exist.\n'
        return ifaces, False, ""

    def _ip_addr(self, rest, brief):
        ifaces, show_lo, problem = self._iface_filter(rest)
        if ifaces is None:
            return "", problem, 1
        host = self.host
        lo_ips = ["127.0.0.1/8"] + [f"{ip}/32" for ip in host.extra]
        lines = []
        if show_lo:
            if brief:
                lines.append(f"{'lo':<16} {'UNKNOWN':<14} {' '.join(lo_ips)} ")
            else:
                lines += ["1: lo: <LOOPBACK,UP,LOWER_UP> mtu 65536 qdisc noqueue state UNKNOWN group default qlen 1000",
                          "    link/loopback 00:00:00:00:00:00 brd 00:00:00:00:00:00"]
                for ip in lo_ips:
                    lines += [f"    inet {ip} scope host lo", "       valid_lft forever preferred_lft forever"]
        for k, i in enumerate(host.ifaces):
            if i not in ifaces:
                continue
            state = "UP" if i.up else "DOWN"
            cidr = f"{i.ip}/{i.network.prefixlen}"
            if brief:
                lines.append(f"{i.name:<16} {state:<14} {cidr if i.up else ''} ")
                continue
            flags = "BROADCAST,MULTICAST,UP,LOWER_UP" if i.up else "BROADCAST,MULTICAST"
            lines += [f"{k + 2}: {i.name}: <{flags}> mtu 1500 qdisc fq_codel state {state} group default qlen 1000",
                      f"    link/ether {i.mac} brd ff:ff:ff:ff:ff:ff"]
            if i.up:
                lines += [f"    inet {cidr} brd {i.network.broadcast_address} scope global {i.name}",
                          "       valid_lft forever preferred_lft forever"]
        return "\n".join(lines) + "\n", "", 0

    def _ip_link(self, rest, brief):
        ifaces, show_lo, problem = self._iface_filter(rest)
        if ifaces is None:
            return "", problem, 1
        lines = []
        if not show_lo:
            pass
        elif brief:
            lines.append(f"{'lo':<16} {'UNKNOWN':<14} 00:00:00:00:00:00 <LOOPBACK,UP,LOWER_UP> ")
        else:
            lines += ["1: lo: <LOOPBACK,UP,LOWER_UP> mtu 65536 qdisc noqueue state UNKNOWN mode DEFAULT group default qlen 1000",
                      "    link/loopback 00:00:00:00:00:00 brd 00:00:00:00:00:00"]
        for k, i in enumerate(self.host.ifaces):
            if i not in ifaces:
                continue
            state = "UP" if i.up else "DOWN"
            flags = "BROADCAST,MULTICAST,UP,LOWER_UP" if i.up else "BROADCAST,MULTICAST"
            if brief:
                lines.append(f"{i.name:<16} {state:<14} {i.mac} <{flags}> ")
            else:
                lines += [f"{k + 2}: {i.name}: <{flags}> mtu 1500 qdisc fq_codel state {state} mode DEFAULT group default qlen 1000",
                          f"    link/ether {i.mac} brd ff:ff:ff:ff:ff:ff"]
        return "\n".join(lines) + "\n", "", 0

    def _dev_for(self, via):
        for i in self.host.ifaces:
            if i.up and via in i.network:
                return i.name
        return "?"

    def _ip_route(self, rest, root):
        action = rest[0] if rest else "show"
        if action in ("show", "list"):
            return self._route_table(), "", 0
        if action == "get":
            return self._route_get(rest[1:])
        if action in ("add", "del", "delete", "replace", "change"):
            if not root:
                return "", "RTNETLINK answers: Operation not permitted\n", 2
            return self._route_change(action, rest[1:])
        return "", f'Command "{action}" is unknown, try "ip route help".\n', 1

    def _route_table(self):
        host, lines = self.host, []
        if host.gateway:
            lines.append(f"default via {host.gateway} dev {self._dev_for(host.gateway)} proto static")
        for net, via in host.routes:
            lines.append(f"{net} via {via} dev {self._dev_for(via)}")
        for i in host.ifaces:
            if i.up:
                lines.append(f"{i.network} dev {i.name} proto kernel scope link src {i.ip}")
        return "".join(line + "\n" for line in lines)

    def _route_get(self, rest):
        if not rest:
            return "", "Usage: ip route get ADDRESS\n", 1
        try:
            dst = _ip(rest[0])
        except ValueError:
            return "", f'Error: any valid prefix is expected rather than "{rest[0]}".\n', 1
        if self.host.owns(dst):
            return f"local {dst} dev lo src {dst}\n", "", 0
        hop = self.world.next_hop(self.host, dst)
        if hop is None:
            return "", "RTNETLINK answers: Network is unreachable\n", 2
        iface, via = hop
        middle = "" if via == dst else f" via {via}"
        return f"{dst}{middle} dev {iface.name} src {iface.ip}\n", "", 0

    def _route_change(self, action, rest):
        if not rest:
            return "", "Usage: sudo ip route add SUBNET via ADDRESS\n", 1
        dest_text = "0.0.0.0/0" if rest[0] == "default" else rest[0]
        try:
            dest = ipaddress.IPv4Network(dest_text if "/" in dest_text else dest_text + "/32")
        except ValueError:
            return "", f'Error: Invalid prefix for given prefix length, or bad address "{rest[0]}".\n', 1
        via = None
        if "via" in rest:
            k = rest.index("via")
            try:
                via = _ip(rest[k + 1])
            except (IndexError, ValueError):
                return "", "Error: inet address is expected after via.\n", 1
        host = self.host
        if action in ("del", "delete"):
            if dest.prefixlen == 0 and host.gateway:
                host.gateway = None
                return "", "", 0
            for item in host.routes:
                if item[0] == dest and (via is None or item[1] == via):
                    host.routes.remove(item)
                    return "", "", 0
            return "", "RTNETLINK answers: No such process\n", 2
        if via is None:
            return "", "In this game, ip route add needs: via ADDRESS\n", 1
        if not any(i.up and via in i.network for i in host.ifaces):
            return "", "Error: Nexthop has invalid gateway.\n", 2
        exists = (host.gateway is not None) if dest.prefixlen == 0 else any(n == dest for n, _v in host.routes)
        if exists and action == "add":
            return "", "RTNETLINK answers: File exists\n", 2
        if dest.prefixlen == 0:
            host.gateway = via
        else:
            host.routes = [r for r in host.routes if r[0] != dest] + [(dest, via)]
        return "", "", 0

    def _ip_neigh(self):
        host, lines = self.host, []
        for i in host.ifaces:
            if not i.up:
                continue
            for other in self.world.hosts.values():
                if other is host:
                    continue
                for j in other.ifaces:
                    if j.up and j.net == i.net:
                        state = "REACHABLE" if j.ip == host.gateway else "STALE"
                        lines.append((j.ip, f"{j.ip} dev {i.name} lladdr {j.mac} {state}"))
        return "".join(text + "\n" for _ip_, text in sorted(lines)), "", 0

    def c_ss(self, args, stdin, tty, root):
        flags, _v, _rest = split_flags(args)
        if "u" in flags and "t" not in flags:
            return "State  Recv-Q Send-Q Local Address:Port  Peer Address:Port Process\n", "", 0
        rows = []
        if "l" in flags or "a" in flags:
            for port, svc in sorted(self.host.services.items()):
                if svc["up"]:
                    rows.append(("LISTEN", "0", "4096", f"{svc['listen']}:{port}", "0.0.0.0:*"))
        if "l" not in flags:
            rows += self._connections()
        lines = [f"{'State':<6} {'Recv-Q':<6} {'Send-Q':<6} {'Local Address:Port':>22}  {'Peer Address:Port':<22} Process"]
        lines += [f"{a:<6} {b:<6} {c:<6} {d:>22}  {e:<22}" for a, b, c, d, e in rows]
        return "\n".join(lines) + "\n", "", 0

    def _connections(self):
        """Open TCP connections of this machine: ssh sessions and load tests."""
        name, rows = self.host.name, []
        for k, s in enumerate(self.sessions):
            peer = s["peer"]
            if peer is None:
                continue
            if s["host"] == name:
                rows.append(("ESTAB", "0", "0", f"{peer['to']}:{peer['port']}", f"{peer['from']}:{50310 + k}"))
            if peer["client"] == name:
                rows.append(("ESTAB", "0", "0", f"{peer['client_ip']}:{50310 + k}", f"{peer['to']}:{peer['port']}"))
        for target, source in sorted(self.world.floods.items()):
            host = self.world.hosts[target]
            ports = [p for p, svc in sorted(host.services.items()) if svc["up"] and self.world.is_http(svc)]
            for port in ports:
                local = host.first_ip()
                for k in range(12):
                    if target == name:
                        rows.append(("ESTAB", "512", "0", f"{local}:{port}", f"{source['seen']}:{41000 + k}"))
                    elif source["client"] == name:
                        rows.append(("ESTAB", "0", "512", f"{source['client_ip']}:{41000 + k}", f"{local}:{port}"))
        return rows

    # ---- network: test

    def _target(self, name, tool):
        ip = self.world.resolve(name)
        if ip is None:
            return None, f"{tool}: {name}: Name or service not known\n"
        return ip, ""

    def c_ping(self, args, stdin, tty, root):
        flags, values, rest = split_flags(args, with_value=("c", "W", "i", "I", "w", "s", "t"))
        if not rest:
            return "", "ping: usage error: Destination address required\n", 2
        count = _count(values.get("c", "4"), None)
        if count is None or count < 1:
            return "", f"ping: invalid argument: '{values.get('c')}'\n", 2
        note = ""
        if count > MAX_PINGS:
            count, note = MAX_PINGS, f"(The game sends at most {MAX_PINGS} packets.)\n"
        name = rest[0]
        ip, problem = self._target(name, "ping")
        if ip is None:
            return "", problem, 2
        t, ok = self.world.round_trip(self.host, ip)
        if t.result == "no_route":
            return "", "ping: connect: Network is unreachable\n", 2
        lines = [f"PING {name} ({ip}) 56(84) bytes of data."]
        received, errors = 0, 0
        routers = max(0, len(t.hops) - 1)
        extra = 11.0 if t.dst_host is not None and t.dst_host.kind == "internet" else 0.0
        times = []
        for seq in range(1, count + 1):
            if ok:
                ms = round(0.045 + 0.4 * len(t.hops) + extra + 0.013 * (seq % 4), 3)
                times.append(ms)
                lines.append(f"64 bytes from {ip}: icmp_seq={seq} ttl={64 - routers} time={ms} ms")
                received += 1
            elif t.result == "unreachable":
                lines.append(f"From {t.src_ip} icmp_seq={seq} Destination Host Unreachable")
                errors += 1
            elif t.result == "ttl":
                last = t.hops[-1]
                lines.append(f"From {last[1]} icmp_seq={seq} Time to live exceeded")
                errors += 1
        loss = round(100 * (count - received) / count)
        errs = f", +{errors} errors" if errors else ""
        lines += ["", f"--- {name} ping statistics ---",
                  f"{count} packets transmitted, {received} received{errs}, {loss}% packet loss, time {1000 * (count - 1) + 3}ms"]
        if times:
            avg = sum(times) / len(times)
            lines.append(f"rtt min/avg/max/mdev = {min(times):.3f}/{avg:.3f}/{max(times):.3f}/0.012 ms")
        return note + "\n".join(lines) + "\n", "", 0 if received else 1

    def _hop_name(self, ip):
        name = self.world.reverse(ip)
        return f"{name} ({ip})" if name else f"{ip} ({ip})"

    def c_traceroute(self, args, stdin, tty, root):
        flags, _values, rest = split_flags(args, with_value=("m", "w", "q", "p", "i"))
        if not rest:
            return "", "Usage: traceroute HOST\n", 2
        name = rest[0]
        ip, problem = self._target(name, "traceroute")
        if ip is None:
            return "", problem, 2
        lines = [f"traceroute to {name} ({ip}), {MAX_HOPS} hops max, 60 byte packets"]
        t = self.world.trace(self.host, ip)
        if t.result == "no_route":
            return "", "connect: Network is unreachable\n", 1
        if t.result == "unreachable":
            lines.append(f" 1  {self._hop_name(t.src_ip)}  3051.2 ms !H  3051.1 ms !H  3051.0 ms !H")
            return "\n".join(lines) + "\n", "", 0
        show = (lambda a: f"{a} ({a})") if "n" in flags else self._hop_name
        for k, (host, addr, nats) in enumerate(t.hops, 1):
            if self.world.reply_ok(host, t, t.nats[:nats]):
                base = 0.4 * k + (11.0 if host.kind == "internet" else 0.0)
                times = "  ".join(f"{base + d:.3f} ms" for d in (0.012, 0.031, 0.047))
                lines.append(f"{k:>2}  {show(addr)}  {times}")
            else:
                lines.append(f"{k:>2}  * * *")
        if t.result == "lost":
            for k in range(len(t.hops) + 1, min(MAX_HOPS, len(t.hops) + 5) + 1):
                lines.append(f"{k:>2}  * * *")
        return "\n".join(lines) + "\n", "", 0

    def c_dig(self, args, stdin, tty, root):
        plus = {a for a in args if a.startswith("+")}
        server = next((a[1:] for a in args if a.startswith("@")), None)
        words = [a for a in args if not a.startswith(("+", "@", "-"))]
        words = [w for w in words if w.upper() not in ("A", "IN")]
        if not words:
            return "", "Usage: dig [@SERVER] NAME [+short]\n", 1
        name = words[0].rstrip(".")
        resolver = self.host.gateway or ipaddress.IPv4Address("127.0.0.53")
        if server:
            try:
                resolver = _ip(server)
            except ValueError:
                return "", f"dig: couldn't get address for '{server}': not found\n", 10
            _t, ok = self.world.round_trip(self.host, resolver)
            if not ok:
                return f";; communications error to {resolver}#53: timed out\n;; no servers could be reached\n", "", 9
        try:
            ip = ipaddress.IPv4Address(name)
        except ValueError:
            ip = self.world.dns.get(name.lower())
        if "+short" in plus:
            return (f"{ip}\n" if ip else ""), "", 0
        status = "NOERROR" if ip else "NXDOMAIN"
        lines = [f"; <<>> DiG 9.18 <<>> {name}", ";; global options: +cmd", ";; Got answer:",
                 f";; ->>HEADER<<- opcode: QUERY, status: {status}, id: 4242",
                 f";; flags: qr rd ra; QUERY: 1, ANSWER: {1 if ip else 0}, AUTHORITY: 0, ADDITIONAL: 1",
                 "", ";; QUESTION SECTION:", f";{name}.\t\t\tIN\tA", ""]
        if ip:
            lines += [";; ANSWER SECTION:", f"{name}.\t\t300\tIN\tA\t{ip}", ""]
        lines += [";; Query time: 12 msec", f";; SERVER: {resolver}#53({resolver}) (UDP)", ""]
        return "\n".join(lines) + "\n", "", 0

    def c_curl(self, args, stdin, tty, root):
        with_value = ("o", "w", "m", "H", "X", "d", "A", "u", "e", "max-time", "connect-timeout",
                      "interface", "resolve", "noproxy", "header", "request", "data", "output",
                      "write-out", "user-agent")
        flags, values, rest = split_flags(args, with_value=with_value)
        if not rest:
            return "", "curl: try 'curl --help' for more information\n", 2
        url = rest[0]
        err, status, body, svc, name = self.world.http_get(self.host, url)
        write_out = values.get("w", values.get("--write-out", ""))
        code_text = f"{status:03d}" if not err else "000"
        tail = write_out.replace("%{http_code}", code_text).replace("\\n", "\n") if write_out else ""
        if err:
            return tail, self._curl_error(err, name, url), self._curl_code(err)
        head = [f"HTTP/1.1 {status} {REASONS.get(status, 'Unknown')}",
                f"Server: {svc.get('version') or svc['name']}",
                "Content-Type: text/html; charset=utf-8",
                f"Content-Length: {len(body.encode())}", ""]
        if "I" in flags or "--head" in flags:
            return "\n".join(head) + "\n" + tail, "", 0
        if "f" in flags and status >= 400:
            return tail, f"curl: (22) The requested URL returned error: {status}\n", 22
        text = body
        if flags & {"i", "v", "--include"}:
            text = "\n".join(head) + "\n" + body
        target = values.get("o", values.get("--output"))
        if target:
            problem = self.write_file(target, text)
            if problem:
                return tail, f"curl: (23) Failed writing body: {target}: {problem}\n", 23
            text = ""
        return text + tail, "", 0

    @staticmethod
    def _curl_error(err, name, url):
        port = re.search(r":(\d+)", url.split("//")[-1])
        port = port.group(1) if port else ("443" if url.lower().startswith("https") else "80")
        return {
            "resolve": f"curl: (6) Could not resolve host: {name}\n",
            "refused": f"curl: (7) Failed to connect to {name} port {port} after 0 ms: Connection refused\n",
            "no_route": f"curl: (7) Failed to connect to {name} port {port} after 0 ms: No route to host\n",
            "unreachable": f"curl: (7) Failed to connect to {name} port {port} after 3067 ms: No route to host\n",
            "timeout": f"curl: (28) Failed to connect to {name} port {port} after 10002 ms: Connection timed out\n",
            "stall": "curl: (28) Operation timed out after 10001 milliseconds with 0 bytes received\n",
            "not_http": "curl: (1) Received HTTP/0.9 when not allowed\n",
            "port": "curl: (3) URL rejected: Port number was not a decimal number between 0 and 65535\n",
        }.get(err, f"curl: (3) URL rejected: Malformed input to a URL function: {url}\n")

    @staticmethod
    def _curl_code(err):
        return {"resolve": 6, "refused": 7, "no_route": 7, "unreachable": 7, "timeout": 28,
                "stall": 28, "not_http": 1}.get(err, 3)

    def c_nmap(self, args, stdin, tty, root):
        _flags, values, targets = split_flags(args, with_value=("p", "e", "T"))
        scans = "".join(a[2:] for a in args if a.startswith("-s"))
        ping_only, versions = "n" in scans, "V" in scans or "-A" in args
        skip_ping, names = "-Pn" in args, "-n" not in args
        if not targets:
            return "", "nmap: no target given. Example: nmap 192.168.1.20\n", 1
        ports = None
        if "p" in values:
            ports = self._nmap_ports(values["p"])
            if ports is None:
                return "", f"nmap: invalid port list: {values['p']}\n", 1
        addresses = []
        for text in targets:
            found, problem = self._nmap_expand(text)
            if problem:
                return "", problem, 1
            addresses.extend(found)
        lines, up = ["Starting Nmap 7.94"], 0
        for text, ip in addresses:
            report = self._nmap_host(text, ip, ping_only, skip_ping, ports, versions, root, names)
            if report:
                up += 1
                lines += report
        if len(addresses) == 1 and not up:
            lines.append("Note: Host seems down. If it is really up, but blocking our ping probes, try -Pn")
        total = len(addresses)
        lines.append(f"Nmap done: {_plural(total, 'IP address', 'IP addresses')} "
                     f"({_plural(up, 'host')} up) scanned in {0.05 + 0.01 * total:.2f} seconds")
        return "\n".join(lines) + "\n", "", 0

    @staticmethod
    def _nmap_ports(spec):
        ports = []
        if spec == "-":
            return list(range(1, 65536))
        for part in spec.split(","):
            m = re.fullmatch(r"(\d*)-(\d*)|(\d+)", part.strip())
            if not m:
                return None
            if m.group(3):
                low = high = int(m.group(3))
            else:
                low, high = int(m.group(1) or 1), int(m.group(2) or 65535)
            if not 1 <= low <= high <= 65535:
                return None
            ports.extend(range(low, high + 1))
        return sorted(set(ports))

    def _nmap_expand(self, text):
        """Return [(label, ip)] for a name, an address or a network."""
        if "/" in text:
            try:
                net = ipaddress.IPv4Network(text, strict=False)
            except ValueError:
                return [], f"nmap: failed to resolve \"{text}\".\n"
            if net.prefixlen < MAX_SCAN_PREFIX:
                return [], f"nmap: the game scans networks of /{MAX_SCAN_PREFIX} or smaller.\n"
            known = set()
            for host in self.world.hosts.values():
                known.update(ip for ip in host.addresses() if ip in net)
            # Unknown addresses never answer, so only the count of them matters.
            found = [(None, ip) for ip in sorted(known)]
            found += [(None, None)] * (net.num_addresses - len(found))
            return found, ""
        ip = self.world.resolve(text)
        if ip is None:
            return [], f"Failed to resolve \"{text}\".\nWARNING: No targets were specified, so 0 hosts scanned.\n"
        return [(text, ip)], ""

    def _nmap_host(self, label, ip, ping_only, skip_ping, ports, versions, root, names):
        if ip is None:
            return None
        t, ok = self.world.round_trip(self.host, ip)
        if not ok and not skip_ping:
            return None
        if label is None or label == str(ip):
            name = self.world.reverse(ip) if names else None
            title = f"{name} ({ip})" if name else str(ip)
        else:
            title = f"{label} ({ip})"
        latency = 0.0004 + 0.0004 * len(t.hops)
        lines = [f"Nmap scan report for {title}", f"Host is up ({latency:.5f}s latency)."]
        if ping_only:
            # Only root sees MAC addresses, and only on its own network.
            if root and len(t.hops) == 1 and t.dst_host is not None:
                mac = next((i.mac for i in t.dst_host.ifaces if i.ip == ip), None)
                if mac:
                    lines.append(f"MAC Address: {mac.upper()} (Unknown)")
            return lines
        return lines + self._nmap_ports_table(ip, ports, versions) + [""]

    def _nmap_ports_table(self, ip, ports, versions):
        target = self.world.owner(ip) or (self.host if ip.is_loopback else None)
        services = target.services if target else {}
        listed = sorted(services) if ports is None else ports
        states = {}
        for port in listed if len(listed) <= 1000 else sorted(set(listed) & set(services)):
            outcome, _t, _svc = self.world.connect(self.host, ip, port)
            states[port] = {"ok": "open", "refused": "closed"}.get(outcome, "filtered")
        scanned = 1000 if ports is None else len(ports)
        # Ports with no service share one state: closed, or filtered without a way back.
        rest, _t, _s = self.world.connect(self.host, ip, 0)
        rest = "closed" if rest == "refused" else "filtered"
        explicit = ports is not None and len(ports) <= 30
        shown = [p for p in sorted(states) if explicit or states[p] == "open"]
        hidden = scanned - len(shown)
        lines = []
        if hidden > 0:
            reason = "conn-refused" if rest == "closed" else "no-response"
            lines.append(f"Not shown: {hidden} {rest} tcp ports ({reason})")
        if not shown:
            if hidden <= 0:
                lines.append("All scanned ports are closed")
            return lines
        lines.append("PORT     STATE    SERVICE" + ("        VERSION" if versions else ""))
        for port in shown:
            svc = services.get(port)
            name = svc["name"] if svc else WELL_KNOWN.get(port, "unknown")
            state = states.get(port, rest)
            row = f"{str(port) + '/tcp':<8} {state:<8} {name:<14}"
            if versions and svc and state == "open":
                row += f" {svc.get('version', '')}"
            lines.append(row.rstrip())
        return lines

    # ---- remote

    def c_ssh(self, args, stdin, tty, root):
        flags, values, rest = split_flags(args, with_value=("p", "l", "i", "o", "J", "L", "R", "D", "F"))
        if not rest:
            return "", "usage: ssh [-p PORT] [user@]HOST [COMMAND]\n", 255
        if len(self.sessions) >= MAX_SESSIONS:
            return "", "ssh: too many nested sessions. Type exit first.\n", 255
        user, _, name = rest[0].rpartition("@")
        user = user or values.get("l") or self.sess["user"]
        if not re.fullmatch(r"[a-z_][a-z0-9_-]{0,31}", user):
            return "", f"ssh: invalid user name '{user}'\n", 255
        port = _count(values.get("p", "22"), 0)
        ip = self.world.resolve(name)
        if ip is None:
            return "", f"ssh: Could not resolve hostname {name}: Name or service not known\n", 255
        outcome, t, svc = self.world.connect(self.host, ip, port)
        reasons = {"refused": "Connection refused", "timeout": "Connection timed out",
                   "no_route": "No route to host", "unreachable": "No route to host"}
        if outcome != "ok":
            return "", f"ssh: connect to host {name} port {port}: {reasons[outcome]}\n", 255
        if svc["name"] != "ssh":
            return "", "kex_exchange_identification: Connection closed by remote host\n", 255
        host = t.dst_host
        host.dirs.add(_home(user))
        self.sessions.append({"host": host.name, "user": user, "cwd": _home(user), "oldpwd": _home(user),
                              "peer": {"client": self.host.name, "client_ip": str(t.src_ip),
                                       "from": str(t.seen_ip), "to": str(ip), "port": port}})
        if len(rest) > 1:
            # ssh HOST COMMAND runs one command there and comes back.
            out, code = self.run_pipeline([self._words_command(rest[1:])], tty)
            self.sessions.pop()
            return out, "", code
        return f"Connected to {host.label} ({ip}) as {user}. Type exit to come back.\n", "", 0

    @staticmethod
    def _words_command(words):
        cmd = Command()
        cmd.argv = [(w, False) for w in words]
        return cmd

    def c_exit(self, args, stdin, tty, root):
        if len(self.sessions) == 1:
            return "", "exit: this is your own machine. To leave the game, type quit in the terminal.\n", 1
        s = self.sessions.pop()
        return f"logout\nConnection to {s['peer']['to']} closed.\n", "", 0

    c_logout = c_exit

    # ---- services

    def c_systemctl(self, args, stdin, tty, root):
        words = [a for a in args if not a.startswith("-")]
        if not words:
            return "", "Usage: systemctl status|start|stop|restart UNIT\n", 1
        action, units = words[0], words[1:]
        if action in ("list-units", "list-unit-files"):
            return self._unit_list(), "", 0
        if action not in ("status", "start", "stop", "restart", "reload", "enable", "disable", "is-active"):
            return "", f"Unknown command verb {action}.\n", 1
        if not units:
            return "", f"Too few arguments. Example: systemctl {action} ssh\n", 1
        out, err, code = [], [], 0
        for unit in units:
            unit = unit[:-8] if unit.endswith(".service") else unit
            svcs = self.host.units(unit)
            if not svcs:
                if action == "status":
                    err.append(f"Unit {unit}.service could not be found.\n")
                    code = 4
                else:
                    err.append(f"Failed to {action} {unit}.service: Unit {unit}.service not found.\n")
                    code = 5
                continue
            if action == "status":
                out.append(self._unit_status(unit, svcs))
                code = code or (0 if all(s["up"] for s in svcs) else 3)
            elif action == "is-active":
                out.append(("active" if svcs[0]["up"] else svcs[0]["state"].split()[0]) + "\n")
                code = code or (0 if svcs[0]["up"] else 3)
            elif not root:
                err.append(f"Failed to {action} {unit}.service: Interactive authentication required.\n"
                           f"Run it with sudo: sudo systemctl {action} {unit}\n")
                code = 1
            else:
                self._unit_change(unit, svcs, action)
        return "".join(out), "".join(err), code

    def _unit_list(self):
        lines = ["UNIT                 LOAD   ACTIVE   SUB     DESCRIPTION"]
        seen = set()
        for svc in self.host.services.values():
            if svc["unit"] in seen:
                continue
            seen.add(svc["unit"])
            active, sub = ("active", "running") if svc["up"] else (svc["state"].split()[0], "dead")
            lines.append(f"{svc['unit'] + '.service':<20} loaded {active:<8} {sub:<7} {svc.get('version', svc['name'])}")
        return "\n".join(lines) + "\n"

    def _unit_status(self, unit, svcs):
        svc = svcs[0]
        if svc["up"]:
            active = "active (running)"
        elif svc["state"] == "failed":
            active = "failed (Result: exit-code)"
        else:
            active = "inactive (dead)"
        dot = "●" if svc["up"] else ("×" if svc["state"] == "failed" else "○")
        lines = [f"{dot} {unit}.service - {svc.get('version', svc['name'])}",
                 f"     Loaded: loaded (/lib/systemd/system/{unit}.service; enabled; preset: enabled)",
                 f"     Active: {active}"]
        log = self.host.logs.get(svc["unit"], [])[-5:]
        if log:
            lines += [""] + log
        return "\n".join(lines) + "\n"

    def _unit_change(self, unit, svcs, action):
        log = self.host.logs.setdefault(svcs[0]["unit"], [])
        stamp = f"Jan 01 10:{len(log) % 60:02d}:00 {self.host.name} systemd[1]:"
        if action in ("stop", "restart"):
            log.append(f"{stamp} Stopped {unit}.service.")
        if action in ("start", "restart", "reload"):
            log.append(f"{stamp} Started {unit}.service.")
        for svc in svcs:
            if action in ("start", "restart", "reload"):
                svc["up"], svc["state"] = True, "active"
            elif action == "stop":
                svc["up"], svc["state"] = False, "inactive"

    def c_journalctl(self, args, stdin, tty, root):
        flags, values, rest = split_flags(args, with_value=("u", "n", "unit", "lines"))
        unit = values.get("u") or values.get("--unit")
        count = _count(values.get("n") or values.get("--lines") or "0", None)
        if count is None:
            return "", "journalctl: the number of lines must be a number\n", 1
        host = self.host
        if unit:
            unit = unit[:-8] if unit.endswith(".service") else unit
            svcs = host.units(unit)
            lines = host.logs.get(svcs[0]["unit"], []) if svcs else []
        else:
            lines = [line for unit_lines in host.logs.values() for line in unit_lines]
        if count:
            lines = lines[-count:]
        if not lines:
            return "-- No entries --\n", "", 0
        return "\n".join(lines) + "\n", "", 0

    # ---- load test

    def c_loadtest(self, args, stdin, tty, root):
        floods = self.world.floods
        if not args:
            return "", "Usage: loadtest HOST or loadtest stop\n", 1
        if args[0] == "stop":
            if not floods:
                return "No load test is running.\n", "", 0
            names = sorted(floods)
            for name in names:
                self._log_http(self.world.hosts[name], "load is back to normal")
            floods.clear()
            return f"Load test on {', '.join(names)} stopped. Its web services answer again.\n", "", 0
        ip = self.world.resolve(args[0])
        if ip is None:
            return "", f"loadtest: {args[0]}: Name or service not known\n", 2
        t, ok = self.world.round_trip(self.host, ip)
        if not ok:
            return "", f"loadtest: {args[0]} does not answer, so there is nothing to load\n", 1
        target = t.dst_host
        floods[target.name] = {"seen": str(t.seen_ip), "client": self.host.name, "client_ip": str(t.src_ip)}
        self._log_http(target, "too many open connections, new requests wait in the queue")
        return (f"Simulated load test: many requests now go to {target.name} ({ip}).\n"
                "Its web services stop answering in time. SSH still works.\n"
                "Load only machines you have permission to test. Stop it with: loadtest stop\n"), "", 0

    @staticmethod
    def _log_http(host, message):
        for svc in host.services.values():
            if World.is_http(svc):
                log = host.logs.setdefault(svc["unit"], [])
                log.append(f"Jan 01 10:{len(log) % 60:02d}:30 {host.name} {svc['unit']}[900]: {message}")

    # ---- arsenal scripts

    def _wired(self, args, allowed):
        flags, values, rest = split_flags(args, with_value=("i", "l"))
        if flags - set(allowed):
            return None, flags, values, rest
        ifaces = self.host.ifaces
        if "i" in values:
            chosen = [i for i in ifaces if i.name == values["i"]]
            if not chosen:
                return "missing", flags, values, rest
            return chosen[0], flags, values, rest
        wired = [i for i in ifaces if not i.name.startswith("wl")] or ifaces
        return (wired[0] if wired else "missing"), flags, values, rest

    def _answers(self, ip):
        return self.world.round_trip(self.host, ip)[1]

    def s_nosudo_debug(self, args, root):
        iface, flags, values, _rest = self._wired(args, "qih")
        if iface is None or "h" in flags:
            return ("Usage: nosudo-debug.sh [-q] [-i IFACE]\n  -q  quick: skip the search for other devices\n"
                    "  -i  interface (default: first wired card)\n"), "", 0 if "h" in flags else 64
        if iface == "missing":
            return "", "[FAIL] No wired card found. Pass its name (see: ip -br link)\n", 64
        lines = ["", f"Link ({iface.name})"]
        if not iface.up:
            lines.append("[FAIL] No link: check the cable, the patch panel and the far device")
            return "\n".join(lines) + "\n", "", 0
        lines += ["[ OK ] Link up, speed 1000 Mb/s", "[INFO] Receive errors: 0", "", "Address",
                  f"[ OK ] Address {iface.ip}/{iface.network.prefixlen}"]
        gw = self.host.gateway
        lines.append(f"[ OK ] Gateway {gw}" if gw else "[WARN] No gateway. Run netcheck.sh -d to try DHCP")
        lines += ["", f"Reachability through {iface.name}"]
        for ip in [x for x in (gw,) if x] + [_ip("8.8.8.8"), _ip("1.1.1.1")]:
            lines.append(f"[ OK ] {ip} answers" if self._answers(ip) else f"[FAIL] {ip} does not answer")
        lines += ["", "IPv6 routers", "none seen"]
        if "q" not in flags:
            lines += ["", f"Devices near {iface.ip}"]
            found = []
            for host in self.world.hosts.values():
                for j in host.ifaces:
                    if host is not self.host and j.up and j.net == iface.net and self._answers(j.ip):
                        found.append((j.ip, f"{str(j.ip):<16} {j.mac}"))
            lines += [text for _ip_, text in sorted(found)] or ["none found"]
        return "\n".join(lines) + "\n", "", 0

    def s_netcheck(self, args, root):
        iface, flags, values, _rest = self._wired(args, "dilh")
        if iface is None or "h" in flags:
            return "Usage: netcheck.sh [-d] [-i IFACE] [-l LABEL]\n", "", 0 if "h" in flags else 64
        if iface == "missing":
            return "", "[FAIL] No wired card found. Pass its name (see: ip -br link)\n", 64
        lines = [f"Testing {iface.name}"]
        if "d" in flags:
            lines.append("[INFO] The game keeps the current address, so -d changes nothing here")
        if "l" in flags:
            lines.append("[INFO] The game does not write logs/cables.csv")

        def finish(code, message):
            return "\n".join(lines + ["", f"RESULT: {message}"]) + "\n", "", code

        if not iface.up:
            return finish(1, "No link: cable dead, unplugged at the far end, or the far device is off")
        lines += ["[ OK ] Link up at 1000 Mb/s", f"[ OK ] Address {iface.ip}/{iface.network.prefixlen}"]
        gw = self.host.gateway
        if gw is None:
            return finish(3, "No gateway (fixed address?). The cable may still be good: use -d")
        if self._answers(gw):
            lines.append(f"[ OK ] Router {gw} answers")
        else:
            lines.append(f"[WARN] Router {gw} does not answer ping (it may block it)")
        router = self.world.owner(gw)
        mac = next((i.mac for i in router.ifaces if i.ip == gw), "unknown") if router else "unknown"
        lines.append(f"[INFO] Router MAC: {mac}")
        internet = False
        for text in ("8.8.8.8", "1.1.1.1"):
            if self._answers(_ip(text)):
                lines.append(f"[ OK ] Internet: {text} answers")
                internet = True
            else:
                lines.append(f"[FAIL] {text} does not answer")
        # The router relays DNS, so names work when the router and the internet do.
        if internet and self._answers(gw) and self.world.dns:
            lines += [f"[ OK ] DNS works ({gw})", "[ OK ] Web works"]
            return finish(0, "INTERNET WORKS on this cable")
        lines.append("[FAIL] DNS does not work")
        if internet:
            return finish(5, "Internet reachable, but DNS or web fails")
        return finish(4, "Router reached but no internet: check the router's line/WAN")

    def s_lan_scan(self, args, root):
        words = [a for a in args if not a.startswith("-")]
        ifaces = self.host.ifaces
        if words and words[0] not in [i.name for i in ifaces] and "/" not in words[0]:
            return "", f"[FAIL] No such interface: {words[0]}\n", 64
        iface_name = words[0] if words and "/" not in words[0] else None
        chosen = [i for i in ifaces if i.name == iface_name] if iface_name else \
            ([i for i in ifaces if not i.name.startswith("wl")] or ifaces)
        if not chosen:
            return "", "[FAIL] No wired card found. Pass its name (see: ip -br link)\n", 64
        subnet = next((w for w in words if "/" in w), None) or f"{chosen[0].ip}/{chosen[0].network.prefixlen}"
        return self.c_nmap(["-sn", "-n", subnet], None, False, root)


# ---------------------------------------------------------------- the game


def translate(level, text):
    """Return a copy of a level with the texts of a translation file in it."""
    level = dict(level)
    for key in ("title", "intro", "outro", "lecture"):
        level[key] = text.get(key, level.get(key, ""))
    labels = text.get("labels") or {}
    level["hosts"] = {name: {**host, "label": labels.get(name, host.get("label", name))}
                      for name, host in level["hosts"].items()}
    missions = []
    for mission, words in zip(level["missions"], text["missions"], strict=True):
        check = dict(mission["check"])
        if "options" in words:
            check["options"] = words["options"]
        if "accept_also" in words:
            check["accept"] = f"(?:{check['accept']})|(?:{words['accept_also']})"
        missions.append({**mission, **{k: words[k] for k in ("title", "task", "hint", "explain")}, "check": check})
    level["missions"] = missions
    return level


class Game:
    def __init__(self, levels, save=None, lang="en", texts=None):
        """texts holds one translation per level, in the same order."""
        self.lang = lang if lang in MESSAGES else "en"
        self.levels = [dict(level) for level in levels or []]
        if texts:
            self.levels = [translate(a, b) for a, b in zip(self.levels, texts, strict=True)]
        if not self.levels:
            raise ValueError("no levels to play")
        self.numbers = [int(level.get("number", k + 1)) for k, level in enumerate(self.levels)]
        self.passed = []
        self._start(0)
        if save is not None:
            self._resume(save)

    def _say(self, key, **values):
        return MESSAGES[self.lang][key].format(**values)

    # ---- public interface

    @property
    def level(self):
        return self.levels[self.index]

    @property
    def state(self):
        return {"version": SAVE_VERSION, "level": self.numbers[self.index], "mission": self.mission_index,
                "passed": list(self.passed), "hinted": sorted(self.hinted), "mistakes": self.mistakes,
                "commands": list(self.commands)}

    def status(self):
        level, missions = self.level, self.missions
        mission = None
        if self.mission_index < len(missions):
            m = missions[self.mission_index]
            check = m.get("check") or {}
            mission = {"number": self.mission_index + 1, "total": len(missions), "title": m.get("title", ""),
                       "task": m.get("task", ""), "options": list(check.get("options") or []),
                       "needs_answer": check.get("type") in ("answer", "choice")}
        return {"level": self.numbers[self.index], "levels": len(self.levels),
                "level_title": level.get("title", ""), "level_complete": mission is None,
                "course_complete": set(self.numbers) <= set(self.passed),
                "passed_levels": list(self.passed), "hints_used": len(self.hinted),
                "mistakes": self.mistakes, "machine": self.shell.sess["host"],
                "prompt": self.shell.prompt(), "mission": mission}

    def input(self, line):
        try:
            return self._input(line)
        except Exception as exc:  # the learner must never see a traceback
            return self._say("crash", error=type(exc).__name__)

    def welcome(self):
        """Text for the start of a session: level intro and current mission."""
        level = self.level
        head = self._say("level_head", n=self.numbers[self.index], title=level.get("title", ""))
        return "\n\n".join(x for x in (head, level.get("intro", ""), self._mission_text(),
                                       self._say("help_line")) if x)

    # ---- level and save handling

    @property
    def missions(self):
        return self.level.get("missions") or []

    def _start(self, index):
        self.index = index
        self.world = World(self.levels[index])
        start = self.levels[index].get("start") or next(iter(self.world.hosts))
        self.shell = Shell(self.world, start)
        self.mission_index = 0
        self.hinted = set()
        self.mistakes = 0
        self.commands = []

    def _resume(self, save):
        if not isinstance(save, dict) or save.get("version") != SAVE_VERSION:
            raise ValueError("the save has an unknown format")
        try:
            index = self.numbers.index(int(save["level"]))
            mission = int(save.get("mission", 0))
            passed = sorted({int(n) for n in save.get("passed", []) if int(n) in self.numbers})
            hinted = {int(n) for n in save.get("hinted", [])}
            mistakes = max(0, int(save.get("mistakes", 0)))
            commands = [str(c) for c in save.get("commands", [])]
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"the save is damaged ({exc})") from None
        self._start(index)
        for line in commands[:MAX_LOGGED]:
            try:
                self.shell.run(line, tty=False)
            except Exception:  # a line that fails now changed nothing then either
                pass
            self.commands.append(line)
        self.mission_index = max(0, min(mission, len(self.missions)))
        self.passed, self.hinted, self.mistakes = passed, hinted, mistakes

    # ---- one line

    def _input(self, line):
        line = re.sub(r"[\x00-\x08\x0a-\x1f\x7f]", " ", str(line)).strip()
        if not line:
            return ""
        if len(line) > MAX_LINE:
            return self._say("too_long", n=MAX_LINE)
        word, _, rest = line.partition(" ")
        if word.lower() in GAME_WORDS:
            return getattr(self, "_w_" + word.lower())(rest.strip())
        return self._shell_line(line)

    def _shell_line(self, line):
        try:
            seq = parse(line)
        except ShellError as exc:
            return str(exc)
        machine = self.shell.sess["host"]
        out = self.shell.run(line).rstrip("\n")
        names = command_names(seq)
        redirects = any(cmd.redirs for _c, pipe in seq for cmd in pipe)
        if (redirects or any(n not in READ_ONLY for n in names)) and len(self.commands) < MAX_LOGGED:
            self.commands.append(line)
        passed = self._check_shell(line, out, machine)
        return "\n\n".join(x for x in (out, passed) if x)

    def _check_shell(self, line, output, machine):
        """machine is where the line was typed, before an ssh or exit in it ran."""
        mission = self._current()
        if mission is None:
            return ""
        check = mission.get("check") or {}
        kind = check.get("type")
        if kind == "command":
            ok = check.get("host") in (None, machine) and self._search(check.get("line", ""), line) and \
                ("output" not in check or self._search(check["output"], output, re.M))
        elif kind == "session":
            ok = self.shell.sess["host"] == check.get("host")
        elif kind == "state":
            ok = self._state_holds(check)
        else:
            return ""
        return self._pass() if ok else ""

    @staticmethod
    def _search(pattern, text, flags=0):
        try:
            return re.search(pattern, text, flags) is not None
        except re.error:
            return False

    def _state_holds(self, check):
        host = self.world.hosts.get(check.get("host") or self.shell.sess["host"])
        if host is None:
            return False
        for path in check.get("dirs") or []:
            if _level_path(path) not in host.dirs:
                return False
        for path, pattern in (check.get("files") or {}).items():
            full = _level_path(path)
            if full not in host.files or not self._search(pattern, host.files[full], re.M):
                return False
        for path in check.get("absent") or []:
            full = _level_path(path)
            if full in host.files or full in host.dirs:
                return False
        for unit, wanted in (check.get("services") or {}).items():
            svcs = host.units(str(unit))
            if not svcs or any(s["up"] != bool(wanted) for s in svcs):
                return False
        if "flooded" in check and (host.name in self.world.floods) != bool(check["flooded"]):
            return False
        return True

    def _current(self):
        if self.mission_index < len(self.missions):
            return self.missions[self.mission_index]
        return None

    def _mission_text(self):
        mission = self._current()
        if mission is None:
            return self._say("complete", n=self.numbers[self.index], next=self._next_level())
        check = mission.get("check") or {}
        lines = [self._say("mission", n=self.mission_index + 1, total=len(self.missions), title=mission.get("title", "")),
                 mission.get("task", "")]
        options = check.get("options") or []
        for letter, option in zip("abcdefghijklmnopqrstuvwxyz", options):
            lines.append(f"  {letter}) {option}")
        if check.get("type") == "choice":
            lines.append(self._say("answer_letter"))
        elif check.get("type") == "answer":
            lines.append(self._say("answer_text"))
        return "\n".join(line for line in lines if line)

    def _pass(self):
        mission = self._current()
        number = self.mission_index + 1
        parts = [self._say("passed", n=number, total=len(self.missions), title=mission.get("title", ""))]
        if mission.get("explain"):
            parts[0] += "\n" + mission["explain"]
        self.mission_index += 1
        if self._current() is not None:
            parts.append(self._mission_text())
            return "\n\n".join(parts)
        level_number = self.numbers[self.index]
        if level_number not in self.passed:
            self.passed = sorted(self.passed + [level_number])
        parts.append(self._say("congrats", n=level_number))
        if self.level.get("outro"):
            parts.append(self.level["outro"])
        parts.append(self._next_level())
        return "\n\n".join(parts)

    def _next_level(self):
        todo = [k for k, n in enumerate(self.numbers) if n not in self.passed]
        if not todo:
            return self._say("all_passed")
        after = [k for k in todo if k > self.index]
        if after:
            k = after[0]
            return self._say("next", n=self.numbers[k], title=self.levels[k].get("title", ""))
        # Past the last level: point back to the lowest level still open.
        k = min(todo, key=lambda j: self.numbers[j])
        return self._say("still_open", n=self.numbers[k], title=self.levels[k].get("title", ""))

    # ---- game words

    def _w_help(self, rest):
        return HELP_IT if self.lang == "it" else HELP

    def _w_mission(self, rest):
        return self._mission_text()

    def _w_hint(self, rest):
        mission = self._current()
        if mission is None:
            return self._mission_text()
        self.hinted.add(self.mission_index)
        return self._say("hint", text=mission.get("hint") or self._say("no_hint"))

    def _w_answer(self, rest):
        mission = self._current()
        if mission is None:
            return self._mission_text()
        check = mission.get("check") or {}
        kind = check.get("type")
        if kind not in ("answer", "choice"):
            return self._say("no_answer")
        text = rest.strip().strip("'\"").strip()
        if not text:
            return self._say("empty_answer" if kind == "answer" else "empty_choice")
        if kind == "answer":
            ok = self._fullmatch(check.get("accept", ""), text)
        else:
            letter = text.lower().rstrip(").").strip()
            options = [str(o).lower() for o in check.get("options") or []]
            accept = str(check.get("accept", "")).lower()
            ok = letter == accept or (accept and len(accept) == 1 and ord(accept) - 97 < len(options)
                                      and text.lower() == options[ord(accept) - 97])
        if ok:
            return self._pass()
        self.mistakes += 1
        return self._say("wrong")

    @staticmethod
    def _fullmatch(pattern, text):
        try:
            return re.fullmatch(pattern, text, re.I) is not None
        except re.error:
            return False

    def _w_map(self, rest):
        level, lines = self.level, [self._say("level_head", n=self.numbers[self.index], title=self.level.get("title", "")), ""]
        # Addresses are the answer to several missions, so they stay hidden until the end.
        known = self.numbers[self.index] in self.passed
        nets = level.get("networks") or {}
        if nets and known:
            lines.append(self._say("networks"))
            lines += [f"  {name:<12} {cidr}" for name, cidr in nets.items()]
            lines.append("")
        lines.append(self._say("machines"))
        for name, host in self.world.hosts.items():
            ips = ", ".join(f"{i.name} {i.ip}/{i.network.prefixlen}" for i in host.ifaces) or self._say("no_address")
            if host.ifaces and not known:
                ips = self._say("hidden")
            here = self._say("here") if name == self.shell.sess["host"] else ""
            lines.append(f"  {host.label} ({name}, {host.kind}): {ips}{here}")
        links = level.get("links") or []
        if links:
            lines += ["", self._say("links")]
            lines += [f"  {a} - {b}{' (Wi-Fi)' if extra else ''}" for a, b, *extra in links]
        return "\n".join(lines)

    def _w_level(self, rest):
        if not rest:
            lines = [self._say("levels")]
            for k, level in enumerate(self.levels):
                mark = self._say("mark_passed" if self.numbers[k] in self.passed else "mark_open")
                here = self._say("current") if k == self.index else ""
                lines.append(f"  {self.numbers[k]}. {level.get('title', '')} ({mark}){here}")
            lines.append(self._say("level_number"))
            return "\n".join(lines)
        number = _count(rest.split()[0], None)
        if number not in self.numbers:
            return self._say("no_level", n=rest.split()[0], levels=", ".join(map(str, self.numbers)))
        passed = self.passed
        self._start(self.numbers.index(number))
        self.passed = passed
        return self.welcome()

    def _w_reset(self, rest):
        passed = self.passed
        self._start(self.index)
        self.passed = passed
        return f"Level {self.numbers[self.index]} restarted. The network is back to its starting state.\n\n" + self._mission_text()
