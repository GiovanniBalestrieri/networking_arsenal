# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
"""Test the game engine and its command line on a small fixture network.

The fixture lives in this file, so the tests do not depend on the level files.
Usage: python3 -m unittest discover -s tests -p 'test_engine.py'
"""
import copy
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location("arsenal_engine", ROOT / "game" / "engine.py")
engine = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(engine)

CRASH = "could not run that line"

# laptop, desktop, web and backend share a LAN behind a NAT router. Router B
# sits behind a link with a far network, and the two routers loop 198.51.100.0/24.
NETWORK = {
    "number": 1,
    "title": "Fixture",
    "intro": "Fixture intro",
    "outro": "Fixture outro",
    "start": "laptop",
    "networks": {"lan": "192.168.1.0/24", "wan": "203.0.113.0/24",
                 "link": "10.0.0.0/30", "far": "192.168.20.0/24"},
    "dns": {"router": "192.168.1.1", "desktop": "192.168.1.20", "backend": "192.168.1.30",
            "web": "192.168.1.40", "farpc": "192.168.20.30", "learn.example": "203.0.113.1"},
    "hosts": {
        "internet": {
            "kind": "internet", "ifaces": [{"name": "eth0", "net": "wan", "ip": "203.0.113.1"}],
            "extra_ips": ["8.8.8.8", "1.1.1.1"],
            "services": {"80": {"name": "http", "unit": "nginx",
                                "pages": {"/": {"status": 200, "body": "Hello from outside\n"}}}},
        },
        "router": {
            "kind": "router", "nat": True, "gateway": "203.0.113.1",
            "ifaces": [{"name": "eth0", "net": "lan", "ip": "192.168.1.1"},
                       {"name": "eth1", "net": "wan", "ip": "203.0.113.2"},
                       {"name": "eth2", "net": "link", "ip": "10.0.0.1"}],
            "routes": ["198.51.100.0/24 via 10.0.0.2"],
            "services": {"22": {"name": "ssh", "unit": "ssh"}},
        },
        "routerb": {
            "kind": "router",
            "ifaces": [{"name": "eth0", "net": "link", "ip": "10.0.0.2"},
                       {"name": "eth1", "net": "far", "ip": "192.168.20.1"}],
            "routes": [{"to": "198.51.100.0/24", "via": "10.0.0.1"}],
            "services": {"22": {"name": "ssh", "unit": "ssh"}},
        },
        "switch": {"kind": "switch"},
        "laptop": {"kind": "pc", "gateway": "192.168.1.1",
                   "ifaces": [{"name": "eth0", "net": "lan", "ip": "192.168.1.10"}]},
        "desktop": {
            "kind": "pc", "ifaces": [{"name": "eth0", "net": "lan", "ip": "192.168.1.20"}],
            "files": {"~/notes.txt": "alpha\nbeta\nalpha\ngamma\nalpha\n"},
            "services": {"22": {"name": "ssh", "version": "OpenSSH 9.6", "unit": "ssh"}},
        },
        "backend": {
            "kind": "server", "gateway": "192.168.1.1",
            "ifaces": [{"name": "eth0", "net": "lan", "ip": "192.168.1.30"}],
            "services": {
                "22": {"name": "ssh", "unit": "ssh"},
                "8000": {"name": "http", "unit": "api", "up": False, "log": "api: out of memory",
                         "pages": {"/health": {"status": 200, "body": "healthy\n"}}},
                "9000": {"name": "http", "unit": "admin", "listen": "127.0.0.1",
                         "pages": {"/": {"status": 200, "body": "admin page\n"}}},
            },
        },
        "web": {
            "kind": "server", "gateway": "192.168.1.1",
            "ifaces": [{"name": "eth0", "net": "lan", "ip": "192.168.1.40"}],
            "services": {
                "22": {"name": "ssh", "unit": "ssh"},
                "80": {"name": "http", "version": "nginx 1.24.0", "unit": "nginx", "pages": {
                    "/": {"status": 200, "body": "<h1>Shop</h1>\n"},
                    "/api/health": {"proxy": "http://backend:8000/health"},
                    "/api/": {"proxy": "http://backend:8000/"}}},
            },
        },
        "farpc": {
            "kind": "pc", "gateway": "192.168.20.1",
            "ifaces": [{"name": "eth0", "net": "far", "ip": "192.168.20.30"}],
            "services": {"22": {"name": "ssh", "unit": "ssh"},
                         "80": {"name": "http", "unit": "nginx",
                                "pages": {"/": {"status": 200, "body": "far page\n"}}}},
        },
    },
    "links": [["router", "switch"], ["switch", "laptop"], ["switch", "desktop"]],
    "missions": [
        {"title": "Address", "task": "Your address?", "hint": "ip addr", "explain": "Well done.",
         "check": {"type": "answer", "accept": r"192\.168\.1\.10(/24)?"}},
        {"title": "Pick", "task": "Pick one", "hint": "b",
         "check": {"type": "choice", "options": ["one", "two", "three"], "accept": "b"}},
        {"title": "Ping", "task": "Ping the internet from the laptop", "hint": "ping",
         "check": {"type": "command", "host": "laptop", "line": r"\bping\b", "output": r"(?<!\d)0% packet loss"}},
        {"title": "Log in", "task": "ssh desktop", "hint": "ssh",
         "check": {"type": "session", "host": "desktop"}},
        {"title": "Files", "task": "Move notes", "hint": "mv",
         "check": {"type": "state", "host": "desktop", "dirs": ["~/work"],
                   "files": {"~/work/notes.txt": "beta"}, "absent": ["~/notes.txt"]}},
        {"title": "Repair", "task": "Start api", "hint": "systemctl",
         "check": {"type": "state", "host": "backend", "services": {"api": True}}},
        {"title": "Load", "task": "Load the web server", "hint": "loadtest",
         "check": {"type": "state", "host": "web", "flooded": True}},
    ],
}


def small_level(number, title):
    return {"number": number, "title": title, "start": "pc",
            "networks": {"lan": "192.168.1.0/24"},
            "hosts": {"pc": {"kind": "pc", "ifaces": [{"name": "eth0", "net": "lan", "ip": "192.168.1.10"}]}},
            "links": [],
            "missions": [{"title": "Only", "task": "Say yes", "check": {"type": "answer", "accept": "yes"}}]}


def levels():
    return [copy.deepcopy(NETWORK), small_level(2, "Second"), small_level(3, "Third")]


class Base(unittest.TestCase):
    def setUp(self):
        self.game = engine.Game(levels())

    def run_lines(self, *lines):
        out = ""
        for line in lines:
            out = self.game.input(line)
            self.assertNotIn(CRASH, out, line)
        return out

    def mission(self):
        m = self.game.status()["mission"]
        return m["number"] if m else None


class RoutingTest(Base):
    def test_connected_network(self):
        out = self.run_lines("ping -c 2 desktop")
        self.assertIn("2 received, 0% packet loss", out)

    def test_nat_carries_replies_from_the_internet(self):
        # The internet host has no route back to 192.168.1.0/24; NAT on the router answers for it.
        self.assertIn(" 0% packet loss", self.run_lines("ping -c 1 8.8.8.8"))
        self.assertIn("Hello from outside", self.run_lines("curl http://learn.example/"))

    def test_missing_route_at_the_source(self):
        self.run_lines("ssh desktop")
        self.assertIn("Network is unreachable", self.run_lines("ping 8.8.8.8"))
        self.assertIn("No route to host", self.run_lines("curl http://8.8.8.8/"))

    def test_missing_neighbour(self):
        self.assertIn("Destination Host Unreachable", self.run_lines("ping -c 1 192.168.1.99"))

    def test_missing_forward_route_gets_lost_upstream(self):
        self.assertIn("100% packet loss", self.run_lines("ping -c 1 farpc"))
        out = self.run_lines("traceroute farpc")
        self.assertIn(" 1  router (192.168.1.1)", out)
        self.assertIn(" 2  learn.example (203.0.113.1)", out)
        self.assertIn(" 3  * * *", out)

    def test_missing_return_route_then_fixed(self):
        self.run_lines("ssh router", "sudo ip route add 192.168.20.0/24 via 10.0.0.2", "exit")
        self.assertIn("100% packet loss", self.run_lines("ping -c 1 farpc"))
        self.assertIn("Connection timed out", self.run_lines("curl http://farpc/"))
        self.assertIn("Connection timed out", self.run_lines("ssh farpc"))
        self.run_lines("ssh router", "ssh 10.0.0.2", "sudo ip route add 192.168.1.0/24 via 10.0.0.1",
                       "exit", "exit")
        self.assertEqual(self.game.status()["machine"], "laptop")
        self.assertIn(" 0% packet loss", self.run_lines("ping -c 1 farpc"))
        self.assertIn("far page", self.run_lines("curl http://farpc/"))
        out = self.run_lines("traceroute farpc")
        self.assertIn(" 2  10.0.0.2 (10.0.0.2)", out)
        self.assertIn(" 3  farpc (192.168.20.30)", out)

    def test_routing_loop(self):
        self.assertIn("Time to live exceeded", self.run_lines("ping -c 1 198.51.100.7"))
        out = self.run_lines("traceroute 198.51.100.7")
        self.assertIn("30  ", out)
        self.assertNotIn("31  ", out)

    def test_route_changes(self):
        self.run_lines("ssh router")
        self.assertIn("Operation not permitted", self.run_lines("ip route add 192.168.20.0/24 via 10.0.0.2"))
        self.assertIn("invalid gateway", self.run_lines("sudo ip route add 192.168.20.0/24 via 10.9.9.9"))
        self.run_lines("sudo ip route add 192.168.20.0/24 via 10.0.0.2")
        self.assertIn("File exists", self.run_lines("sudo ip route add 192.168.20.0/24 via 10.0.0.2"))
        self.assertIn("192.168.20.0/24 via 10.0.0.2 dev eth2", self.run_lines("ip route"))
        self.run_lines("sudo ip route del 192.168.20.0/24")
        self.assertNotIn("192.168.20.0/24 via", self.run_lines("ip route"))

    def test_look_commands(self):
        self.assertIn("inet 192.168.1.10/24", self.run_lines("ip addr"))
        self.assertRegex(self.run_lines("ip -br addr"), r"eth0\s+UP\s+192\.168\.1\.10/24")
        self.assertIn("default via 192.168.1.1 dev eth0", self.run_lines("ip route"))
        self.assertIn("192.168.1.1 dev eth0 lladdr 02:00:00:00:", self.run_lines("ip neigh"))
        self.assertRegex(self.run_lines("ip -br link"), r"eth0\s+UP\s+02:00:00:00:")
        self.assertEqual(self.run_lines("hostname -I"), "192.168.1.10 ")
        self.assertEqual(self.run_lines("whoami"), "student")
        self.assertEqual(self.run_lines("dig +short learn.example"), "203.0.113.1")
        self.assertIn("status: NXDOMAIN", self.run_lines("dig nothing.example"))

    def test_nmap(self):
        out = self.run_lines("nmap -sn 192.168.1.0/24")
        self.assertIn("256 IP addresses (5 hosts up)", out)
        self.assertIn("desktop (192.168.1.20)", out)
        out = self.run_lines("nmap -sV web")
        self.assertRegex(out, r"80/tcp\s+open\s+http\s+nginx 1.24.0")
        out = self.run_lines("nmap -p 22,8000,9000 backend")
        self.assertRegex(out, r"22/tcp\s+open")
        self.assertRegex(out, r"8000/tcp\s+closed")
        self.assertRegex(out, r"9000/tcp\s+closed")
        self.assertIn("/16 or smaller", self.run_lines("nmap -sn 10.0.0.0/8"))

    def test_arsenal_scripts(self):
        out = self.run_lines("./diagnostics/ethernet/nosudo-debug.sh")
        self.assertIn("[ OK ] Gateway 192.168.1.1", out)
        self.assertIn("[ OK ] 1.1.1.1 answers", out)
        self.assertIn("RESULT: INTERNET WORKS", self.run_lines("netcheck.sh"))
        self.assertIn("Nmap scan report for 192.168.1.20", self.run_lines("lan-scan.sh"))
        self.run_lines("ssh desktop")
        self.assertIn("RESULT: No gateway", self.run_lines("netcheck.sh"))


class HttpTest(Base):
    def test_status_codes_and_errors(self):
        self.assertEqual(self.run_lines("curl http://web/"), "<h1>Shop</h1>")
        self.assertIn("HTTP/1.1 200 OK", self.run_lines("curl -i http://web/"))
        out = self.run_lines("curl http://web/missing")
        self.assertIn("404 Not Found", out)
        self.assertIn("HTTP/1.1 404 Not Found", self.run_lines("curl -i http://web/missing"))
        self.assertIn("Connection refused", self.run_lines("curl http://web:8080/"))
        self.assertIn("Could not resolve host: nowhere", self.run_lines("curl http://nowhere/"))
        self.assertEqual(self.run_lines("curl -s -o /dev/null -w '%{http_code}' http://web/"), "200")

    def test_proxy_502_then_restart(self):
        self.assertIn("502 Bad Gateway", self.run_lines("curl http://web/api/health"))
        self.assertIn("HTTP/1.1 502 Bad Gateway", self.run_lines("curl -i http://web/api/orders"))
        self.assertIn("Connection refused", self.run_lines("curl http://backend:8000/health"))
        self.run_lines("ssh backend")
        self.assertIn("failed", self.run_lines("systemctl status api"))
        self.assertIn("out of memory", self.run_lines("journalctl -u api"))
        self.assertIn("authentication required", self.run_lines("systemctl restart api"))
        self.run_lines("sudo systemctl restart api")
        self.assertIn("active (running)", self.run_lines("systemctl status api"))
        self.assertIn("Started api.service", self.run_lines("journalctl -u api -n 1"))
        self.assertIn("could not be found", self.run_lines("systemctl status nothing"))
        self.run_lines("exit")
        self.assertEqual(self.run_lines("curl http://web/api/health"), "healthy")
        self.assertIn("HTTP/1.1 404", self.run_lines("curl -i http://web/api/other"))

    def test_loopback_service(self):
        self.assertIn("Connection refused", self.run_lines("curl http://backend:9000/"))
        self.run_lines("ssh backend")
        self.assertEqual(self.run_lines("curl http://localhost:9000/"), "admin page")
        self.assertIn("127.0.0.1:9000", self.run_lines("ss -tln"))

    def test_loadtest(self):
        self.assertIn("Simulated load test", self.run_lines("loadtest web"))
        self.assertIn("Operation timed out", self.run_lines("curl http://web/"))
        self.assertIn("Operation timed out", self.run_lines("curl http://web/api/health"))
        self.assertIn("flooded", json.dumps(NETWORK["missions"][-1]["check"]))
        self.assertIn("Connected to", self.run_lines("ssh web"))
        self.assertIn("192.168.1.10:41000", self.run_lines("ss -tn"))
        self.assertIn("too many open connections", self.run_lines("journalctl -u nginx"))
        self.run_lines("exit")
        self.assertIn("stopped", self.run_lines("loadtest stop"))
        self.assertEqual(self.run_lines("curl http://web/"), "<h1>Shop</h1>")
        self.assertIn("No load test is running", self.run_lines("loadtest stop"))
        self.assertIn("does not answer", self.run_lines("loadtest farpc"))


class SessionTest(Base):
    def test_ssh_and_exit(self):
        self.assertIn("Connected to desktop", self.run_lines("ssh student@desktop"))
        status = self.game.status()
        self.assertEqual(status["machine"], "desktop")
        self.assertEqual(status["prompt"], "student@desktop:~$ ")
        self.assertEqual(self.run_lines("hostname"), "desktop")
        self.assertIn("192.168.1.20:22", self.run_lines("ss -tn"))
        self.assertIn("Connection refused", self.run_lines("ssh 192.168.1.10"))
        self.assertIn("Connection to 192.168.1.20 closed", self.run_lines("exit"))
        self.assertIn("this is your own machine", self.run_lines("exit"))
        self.assertEqual(self.game.status()["machine"], "laptop")

    def test_ssh_errors_and_root(self):
        self.assertIn("Could not resolve hostname nowhere", self.run_lines("ssh nowhere"))
        self.assertIn("port 22: Connection timed out", self.run_lines("ssh farpc"))
        self.run_lines("ssh root@desktop")
        self.assertEqual(self.game.status()["prompt"], "root@desktop:~# ")
        self.assertEqual(self.run_lines("pwd"), "/root")

    def test_ssh_command_and_nesting_limit(self):
        self.assertEqual(self.run_lines("ssh desktop hostname"), "desktop")
        self.assertEqual(self.game.status()["machine"], "laptop")
        for _ in range(10):
            out = self.game.input("ssh desktop")
        self.assertIn("too many nested sessions", out)


class FileTest(Base):
    def test_file_commands(self):
        self.run_lines("ssh desktop", "mkdir -p projects/site", "cd projects/site",
                       'echo "hello" > notes.txt', "echo world >> notes.txt",
                       "cp notes.txt backup.txt", "mv backup.txt old.txt")
        self.assertEqual(self.run_lines("cat notes.txt"), "hello\nworld")
        self.assertEqual(self.run_lines("ls"), "notes.txt  old.txt")
        self.assertIn("-rw-r--r-- 1 student student", self.run_lines("ls -l"))
        self.assertEqual(self.run_lines("ls | wc -l"), "2")
        self.assertEqual(self.run_lines("pwd"), "/home/student/projects/site")
        self.assertEqual(self.run_lines("cat *.txt | wc -l"), "4")
        self.run_lines("rm old.txt", "cd ../..")
        self.assertEqual(self.run_lines("ls projects/site"), "notes.txt")
        self.assertIn("Is a directory", self.run_lines("rm projects"))
        self.run_lines("rm -r projects")
        self.assertIn("No such file or directory", self.run_lines("ls projects"))
        self.assertIn("cannot create directory", self.run_lines("mkdir a/b"))
        self.assertIn("No such file", self.run_lines("cat missing.txt"))
        self.assertIn("No such file or directory", self.run_lines("echo x > nowhere/file.txt"))

    def test_paths(self):
        self.run_lines("cd ../../../../..")
        self.assertEqual(self.run_lines("pwd"), "/")
        self.run_lines("cd ~")
        self.assertEqual(self.run_lines("pwd"), "/home/student")
        self.run_lines("cd /tmp", "cd -")
        self.assertEqual(self.run_lines("pwd"), "/home/student")
        self.assertEqual(self.run_lines("echo ~/x $USER"), "/home/student/x student")
        self.assertEqual(self.run_lines("echo '~' '$HOME'"), "~ $HOME")
        self.assertEqual(self.run_lines("cat /etc/hostname"), "laptop")
        self.assertIn("refusing to remove", self.run_lines("rm -rf /"))

    def test_pipes_and_text(self):
        self.run_lines("ssh desktop")
        self.assertEqual(self.run_lines("sort notes.txt | uniq -c | sort -rn | head -1"), "      3 alpha")
        self.assertEqual(self.run_lines("grep -c alpha notes.txt"), "3")
        self.assertEqual(self.run_lines("grep -v alpha notes.txt"), "beta\ngamma")
        self.assertEqual(self.run_lines("grep -iE 'BETA|GAMMA' notes.txt"), "beta\ngamma")
        self.assertEqual(self.run_lines("grep 'beta|gamma' notes.txt"), "")
        self.assertEqual(self.run_lines("grep -o 'a$' notes.txt | wc -l"), "5")
        self.assertEqual(self.run_lines("tail -n 2 notes.txt"), "gamma\nalpha")
        self.assertEqual(self.run_lines("sort -r notes.txt | uniq"), "gamma\nbeta\nalpha")
        self.assertEqual(self.run_lines("ls nothing || echo fallback"),
                         "ls: cannot access 'nothing': No such file or directory\nfallback")
        self.assertEqual(self.run_lines("false && echo no ; echo yes"), "yes")
        self.run_lines("ip route > route.txt")
        # The desktop has no gateway, so only its own network is listed.
        self.assertEqual(self.run_lines("cat route.txt"), "192.168.1.0/24 dev eth0 proto kernel scope link src 192.168.1.20")
        self.run_lines("ip addr >> route.txt")
        self.assertIn("192.168.1.20/24", self.run_lines("cat route.txt"))

    def test_grep_safety(self):
        self.assertIn("too complex", self.run_lines("grep -E '(a+)+$' /etc/hostname"))
        self.assertIn("too long", self.run_lines("grep " + "a" * 300 + " /etc/hostname"))
        self.assertIn("grep:", self.run_lines("grep -E '([' /etc/hostname"))


class CheckTest(Base):
    def test_every_check_type_in_order(self):
        self.assertEqual(self.mission(), 1)
        self.assertIn("Not quite", self.run_lines("answer 192.168.1.1"))
        self.assertIn("PASSED: mission 1/7", self.run_lines("answer 192.168.1.10"))
        self.assertIn("a) one", self.run_lines("mission"))
        self.run_lines("answer c")
        self.assertEqual(self.mission(), 2)
        self.run_lines("answer b)")
        self.assertEqual(self.mission(), 3)
        self.assertIn("not through an answer", self.run_lines("answer yes"))
        self.run_lines("ping -c 1 192.168.1.99")      # 100% loss: no pass
        self.assertEqual(self.mission(), 3)
        self.run_lines("ping -c 1 desktop")
        self.assertEqual(self.mission(), 4)
        self.run_lines("ssh desktop")
        self.assertEqual(self.mission(), 5)
        self.run_lines("mkdir work", "cp notes.txt work/")
        self.assertEqual(self.mission(), 5)           # the original still exists
        self.run_lines("rm notes.txt")
        self.assertEqual(self.mission(), 6)
        self.run_lines("exit", "ssh backend", "sudo systemctl start api")
        self.assertEqual(self.mission(), 7)
        out = self.run_lines("loadtest web")
        self.assertIn("CONGRATS! LEVEL 1 PASSED", out)
        self.assertIn("Fixture outro", out)
        self.assertIn("Next: level 2, Second. Type: level 2", out)
        status = self.game.status()
        self.assertTrue(status["level_complete"])
        self.assertIsNone(status["mission"])
        self.assertEqual(status["passed_levels"], [1])
        self.assertEqual(status["mistakes"], 2)

    def test_command_check_host(self):
        self.run_lines("answer 192.168.1.10", "answer b", "ssh desktop")
        self.run_lines("ssh router ping -c 1 192.168.1.1")
        self.assertEqual(self.mission(), 3, "typed on the desktop")
        self.run_lines("exit && ping -c 1 192.168.1.20")
        self.assertEqual(self.game.status()["machine"], "laptop")
        self.assertEqual(self.mission(), 3, "the line was typed on the desktop, though ping ran on the laptop")
        self.run_lines("ping -c 1 192.168.1.20")
        self.assertEqual(self.mission(), 4)

    def test_hints_and_words(self):
        self.assertIn("Hint: ip addr", self.run_lines("hint"))
        self.run_lines("hint")
        self.assertEqual(self.game.status()["hints_used"], 1)
        self.assertIn("Machines:", self.run_lines("map"))
        self.assertIn("1. Fixture (open)", self.run_lines("level"))
        self.assertIn("There is no level 9", self.run_lines("level 9"))
        self.assertIn("Game words:", self.run_lines("help"))
        self.assertIn("command not found", self.run_lines("frobnicate"))

    def test_next_level_messages(self):
        game = engine.Game(levels())
        game.input("level 3")
        out = game.input("answer yes")
        self.assertIn("CONGRATS! LEVEL 3 PASSED", out)
        self.assertNotIn("Next: level", out)
        self.assertIn("Level 1, Fixture, is not passed yet. Type: level 1", out)
        game.input("level 2")
        self.assertIn("Level 1, Fixture, is not passed yet", game.input("answer yes"))
        self.assertFalse(game.status()["course_complete"])
        game.input("level 1")
        for line in ("answer 192.168.1.10", "answer b", "ping -c 1 desktop", "ssh desktop",
                     "mkdir work", "mv notes.txt work/", "exit", "ssh backend",
                     "sudo systemctl start api"):
            game.input(line)
        out = game.input("loadtest web")
        self.assertIn("You passed every level of the course", out)
        self.assertNotIn("Next: level", out)
        self.assertTrue(game.status()["course_complete"])

    def test_reset_and_level_switch(self):
        self.run_lines("answer 192.168.1.10", "ssh desktop", "rm notes.txt")
        self.assertIn("restarted", self.run_lines("reset"))
        self.assertEqual(self.mission(), 1)
        self.assertEqual(self.game.status()["machine"], "laptop")
        self.run_lines("ssh desktop")
        self.assertIn("notes.txt", self.run_lines("ls"))
        self.assertIn("Level 2: Second", self.run_lines("level 2"))
        self.assertEqual(self.game.status()["level"], 2)


class SaveTest(Base):
    def test_save_and_resume(self):
        self.run_lines("answer 192.168.1.10", "hint", "ip addr", "ssh desktop", "mkdir -p a/b",
                       "cd a", "echo kept > b/f.txt", "ssh backend", "sudo systemctl start api", "exit")
        state = json.loads(json.dumps(self.game.state))
        self.assertNotIn("answer 192.168.1.10", state["commands"])
        self.assertNotIn("hint", state["commands"])
        self.assertNotIn("ip addr", state["commands"])
        again = engine.Game(levels(), save=state)
        self.assertEqual(again.status(), self.game.status())
        self.assertEqual(again.input("cat b/f.txt"), "kept")
        self.assertEqual(again.input("pwd"), "/home/student/a")
        again.input("exit")
        self.assertEqual(again.input("curl http://web/api/health"), "healthy")
        self.assertEqual(again.state["commands"][:len(state["commands"])], state["commands"])

    def test_damaged_saves(self):
        for save in ({"version": 99}, {"version": 1, "level": 42}, {"version": 1, "level": "x"}, [], "x"):
            with self.subTest(save=save):
                with self.assertRaises(ValueError):
                    engine.Game(levels(), save=save)


class MalformedInputTest(Base):
    LINES = [
        '"', "'", 'echo "unclosed', "|", "| grep x", "ls |", "ls ||", "&&", "ls && ", ";", ";;",
        "ls >", "> ", "cat <", "ls > > x", "&", "ls &", "grep", "grep -E '('", "grep '[' x",
        "ping", "ping -c", "ping -c abc 8.8.8.8", "ping -c 99999999999 8.8.8.8", "ping -c -1 x",
        "cd ../../../../../../..", "cat ../../../etc/hostname", "ls ~nobody", "cd ~/../../..",
        "echo $", "echo ${", "echo \\", "nmap", "nmap -p 0 desktop", "nmap -p x desktop",
        "nmap -p 1-99999 desktop", "curl", "curl http://", "curl http://web:99999/", "curl ://x",
        "ssh", "ssh @", "ssh bad user@desktop", "ip", "ip route add", "sudo", "sudo sudo",
        "sudo ip route add x via y", "systemctl", "systemctl start", "journalctl -n x",
        "head -n x", "tail -f x", "sort -z", "uniq -c", "wc", "dig", "traceroute", "loadtest",
        "answer", "level", "level x", "level 1 2", "mission extra", "x" * 5000, "\x00\x01\x1b[2J",
        "ls *[", "mv", "cp a", "rm", "touch", "mkdir", "echo `id`", "$(id)", "a\tb", "🙂",
    ]

    def test_no_line_crashes(self):
        for line in self.LINES:
            with self.subTest(line=line):
                out = self.game.input(line)
                self.assertIsInstance(out, str)
                self.assertNotIn(CRASH, out)
        self.assertIsInstance(self.game.input(None), str)
        json.dumps(self.game.state)

    def test_ping_count_is_capped(self):
        out = self.run_lines("ping -c 1000 desktop")
        self.assertIn("10 packets transmitted", out)


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        folder = Path(self.tmp.name) / "levels"
        folder.mkdir()
        for level in levels():
            (folder / f"level-{level['number']}.json").write_text(json.dumps(level))
        self.save = Path(self.tmp.name) / "save" / "progress.json"
        self.env = {**os.environ, "ARSENAL_LANG": "en", "ARSENAL_SAVE": str(self.save), "ARSENAL_LEVELS": str(folder),
                    "PYTHONDONTWRITEBYTECODE": "1"}

    def tearDown(self):
        self.tmp.cleanup()

    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "game" / "cli.py"), *args], env=self.env,
                              capture_output=True, text=True, timeout=60, check=False)

    def test_do_and_status(self):
        done = self.cli("do", "answer 192.168.1.10", "--json")
        self.assertEqual(done.returncode, 0, done.stderr)
        data = json.loads(done.stdout)
        self.assertIn("PASSED", data["output"])
        self.assertEqual(data["status"]["mission"]["number"], 2)
        self.assertTrue(self.save.is_file())
        self.assertEqual(self.cli("do", "ssh desktop").returncode, 0)
        plain = self.cli("do", "hostname")
        self.assertEqual(plain.stdout.strip(), "desktop")
        status = json.loads(self.cli("status").stdout)
        self.assertEqual(status["machine"], "desktop")
        self.assertEqual(status["mission"]["number"], 2)

    def test_damaged_save(self):
        self.save.parent.mkdir(parents=True)
        self.save.write_text("{not json")
        done = self.cli("status")
        self.assertEqual(done.returncode, 1)
        self.assertIn("damaged", done.stderr)
        self.assertNotIn("Traceback", done.stderr)

    def test_usage_error(self):
        done = self.cli("nonsense")
        self.assertEqual(done.returncode, 64)


if __name__ == "__main__":
    unittest.main()
