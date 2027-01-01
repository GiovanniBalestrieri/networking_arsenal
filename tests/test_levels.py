# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
"""Check the level files, and play every solution when the engine is present.

Usage: python3 -m unittest tests/test_levels.py
"""
import importlib.util
import ipaddress
import itertools
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENGINE = ROOT / "game" / "engine.py"
LEVELS = [
    json.loads(path.read_text(encoding="utf-8"))
    for path in sorted((ROOT / "game" / "levels").glob("level-*.json"))
]

KINDS = {"pc", "server", "router", "switch", "internet"}
CHECK_FIELDS = {
    "answer": {"accept"},
    "choice": {"options", "accept"},
    "command": {"line", "output"},
    "session": {"host"},
    "state": {"host"},
}
STATE_CONDITIONS = {"dirs", "files", "absent", "services", "flooded"}
DOCUMENTATION_NETS = [
    ipaddress.ip_network(net)
    for net in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24")
]
PUBLIC_RESOLVERS = {"8.8.8.8", "1.1.1.1"}

# Plausible mistakes: each must be rejected by the mission with this title.
WRONG_ANSWERS = {
    "Find your address": ["127.0.0.1", "192.168.1.1", "192.168.1.100", "192.168.1.10/16"],
    "Find the way out": ["192.168.1.10", "192.168.1.0/24", "203.0.113.1"],
    "Look up a name": ["8.8.8.8", "203.0.113.8", "learn.example"],
    "Find the desktop": ["192.168.1.1", "192.168.1.10", "192.168.1.2"],
    "Let a script check": ["8.8.8.8", "192.168.1.1", "1.1.1"],
    "Find the door for SSH": ["3389", "2", "222", "22/udp"],
    "Spot the remote desktop": ["22", "338", "33890"],
    "See the error": ["200", "404", "500", "50"],
    "Find the faulty machine": ["frontend", "192.168.1.30", "router", "192.168.1.4"],
    "Read the log": ["disk", "api", "time", "out of"],
    "Find the risky service": ["22", "80", "8000", "ssh"],
    "Find the password guesser": ["192.168.1.10", "198.51.100.77", "192.0.2.15"],
    "Find your network": ["192.168.11.50", "192.168.10.0/24", "192.168.11.0/16"],
    "Find your router": ["192.168.11.50", "192.168.10.1", "10.0.0.1"],
    "Trace the path": ["1", "3", "12"],
    "Map the far network": ["192.168.20.30", "192.168.21.1", "192.168.20.10"],
    "Identify the web server": ["http", "ssh", "apache", "80"],
    "Find the lost packets": ["192.168.11.1", "10.0.0.2", "192.168.21.60"],
    "Find the source": ["192.168.20.30", "192.168.11.1", "192.168.10.20"],
}


def each_mission():
    for level in LEVELS:
        for index, mission in enumerate(level["missions"]):
            yield level, index, mission


def name_of(level, index, mission):
    return f"level {level['number']} mission {index + 1}: {mission['title']}"


class SchemaTest(unittest.TestCase):
    def test_level_fields(self):
        self.assertEqual([level["number"] for level in LEVELS], [1, 2, 3])
        for level in LEVELS:
            with self.subTest(level=level["number"]):
                for field in ("title", "intro", "outro", "lecture", "start"):
                    self.assertIsInstance(level[field], str)
                    self.assertTrue(level[field].strip())
                self.assertTrue((ROOT / level["lecture"]).is_file())
                self.assertIn(level["start"], level["hosts"])
                self.assertTrue(level["missions"])
                titles = [mission["title"] for mission in level["missions"]]
                self.assertEqual(len(titles), len(set(titles)))

    def test_hosts(self):
        for level in LEVELS:
            for key, host in level["hosts"].items():
                with self.subTest(level=level["number"], host=key):
                    self.assertTrue(host["label"])
                    self.assertIn(host["kind"], KINDS)
                    self.assertEqual(host["kind"] == "switch", not host.get("ifaces"))
                    for port, service in host.get("services", {}).items():
                        self.assertIn(int(port), range(1, 65536))
                        self.assertTrue(service["name"])
                        self.assertTrue(service["unit"])
                        for page in service.get("pages", {}).values():
                            self.assertTrue("proxy" in page or {"status", "body"} <= set(page))

    def test_addresses(self):
        for level in LEVELS:
            nets = {name: ipaddress.ip_network(net) for name, net in level["networks"].items()}
            seen = []
            for key, host in level["hosts"].items():
                own = []
                for card in host.get("ifaces", []):
                    with self.subTest(level=level["number"], host=key, card=card["name"]):
                        net, ip = nets[card["net"]], ipaddress.ip_address(card["ip"])
                        self.assertIn(ip, net)
                        self.assertNotIn(ip, (net.network_address, net.broadcast_address))
                        own.append(net)
                        seen.append(card["ip"])
                seen.extend(host.get("extra_ips", []))
                hops = [host["gateway"]] if host.get("gateway") else []
                hops += [route["via"] for route in host.get("routes", [])]
                for hop in hops:
                    with self.subTest(level=level["number"], host=key, hop=hop):
                        self.assertTrue(any(ipaddress.ip_address(hop) in net for net in own))
            with self.subTest(level=level["number"]):
                self.assertEqual(len(seen), len(set(seen)), "duplicate address")
                for name, address in level.get("dns", {}).items():
                    self.assertIn(address, seen, name)
                for host in level["hosts"].values():
                    if host.get("gateway"):
                        self.assertIn(host["gateway"], seen)

    def test_public_addresses_are_reserved_for_examples(self):
        for level in LEVELS:
            for text in re.findall(r"(?<![\d.])\d+\.\d+\.\d+\.\d+(?![\d.]*\d)", json.dumps(level)):
                with self.subTest(level=level["number"], address=text):
                    ip = ipaddress.ip_address(text)
                    self.assertTrue(
                        ip.is_private
                        or ip.is_unspecified
                        or text in PUBLIC_RESOLVERS
                        or any(ip in net for net in DOCUMENTATION_NETS)
                    )

    def test_links(self):
        for level in LEVELS:
            linked = set()
            for link in level["links"]:
                with self.subTest(level=level["number"], link=link):
                    self.assertIn(len(link), (2, 3))
                    self.assertLessEqual(set(link[:2]), set(level["hosts"]))
                    self.assertEqual(link[2:], ["wifi"] if len(link) == 3 else [])
                    linked.update(link[:2])
            self.assertEqual(linked, set(level["hosts"]))

    def test_map_positions(self):
        for level in LEVELS:
            for key, host in level["hosts"].items():
                with self.subTest(level=level["number"], host=key):
                    # Half a box must fit between the centre and each border.
                    self.assertTrue(75 <= host["x"] <= 1125)
                    self.assertTrue(40 <= host["y"] <= 580)
            for (a, one), (b, two) in itertools.combinations(level["hosts"].items(), 2):
                with self.subTest(level=level["number"], pair=(a, b)):
                    self.assertTrue(
                        abs(one["x"] - two["x"]) >= 150 or abs(one["y"] - two["y"]) >= 80
                    )

    def test_missions(self):
        for level, index, mission in each_mission():
            with self.subTest(name_of(level, index, mission)):
                for field in ("title", "task", "hint", "explain"):
                    self.assertTrue(mission[field].strip())
                self.assertTrue(mission["solution"])
                check = mission["check"]
                self.assertLessEqual(CHECK_FIELDS[check["type"]], set(check))
                for field in ("accept", "line", "output"):
                    if field in check:
                        re.compile(check[field])
                if "host" in check:
                    self.assertIn(check["host"], level["hosts"])
                if check["type"] == "state":
                    conditions = set(check) - {"type", "host"}
                    self.assertTrue(conditions)
                    self.assertLessEqual(conditions, STATE_CONDITIONS)
                    for pattern in check.get("files", {}).values():
                        re.compile(pattern)
                    units = {
                        service["unit"]
                        for service in level["hosts"][check["host"]].get("services", {}).values()
                    }
                    self.assertLessEqual(set(check.get("services", {})), units)

    def test_choices(self):
        for level in LEVELS:
            letters = []
            for mission in level["missions"]:
                check = mission["check"]
                if check["type"] != "choice":
                    continue
                with self.subTest(level=level["number"], mission=mission["title"]):
                    self.assertGreaterEqual(len(check["options"]), 3)
                    self.assertEqual(len(check["options"]), len(set(check["options"])))
                    self.assertIn(check["accept"], "abcdefgh"[: len(check["options"])])
                    letters.append(check["accept"])
            self.assertEqual(len(letters), len(set(letters)), "the correct letter must vary")

    def test_answers(self):
        for level, index, mission in each_mission():
            if mission["check"]["type"] != "answer":
                continue
            with self.subTest(name_of(level, index, mission)):
                accept = re.compile(mission["check"]["accept"], re.IGNORECASE)
                given = mission["solution"][-1].removeprefix("answer ")
                self.assertTrue(accept.fullmatch(given))
                self.assertFalse(accept.fullmatch(""))
                # A task may name the answer only next to a wrong candidate.
                words = re.findall(r"[\w./-]*\w", mission["task"])
                if given in words:
                    self.assertTrue(set(WRONG_ANSWERS[mission["title"]]) & set(words))
                for wrong in WRONG_ANSWERS[mission["title"]]:
                    self.assertFalse(accept.fullmatch(wrong), wrong)


@unittest.skipUnless(ENGINE.is_file(), "game/engine.py is missing")
class PlayTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("arsenal_engine", ENGINE)
        cls.engine = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.engine)

    def start(self, level):
        game = self.engine.Game(LEVELS)
        game.input(f"level {level['number']}")
        return game

    def assert_on_mission(self, game, number, message):
        mission = game.status()["mission"]
        self.assertIsNotNone(mission, message)
        self.assertEqual(mission["number"], number, message)

    def test_solutions(self):
        for level in LEVELS:
            with self.subTest(level=level["number"]):
                game = self.start(level)
                for index, mission in enumerate(level["missions"]):
                    name = name_of(level, index, mission)
                    for line in mission["solution"]:
                        self.assert_on_mission(game, index + 1, f"{name}: early, before {line!r}")
                        output = game.input(line)
                    if index + 1 < len(level["missions"]):
                        self.assert_on_mission(game, index + 2, f"{name}: {line!r} gave\n{output}")
                status = game.status()
                self.assertTrue(status["level_complete"])
                self.assertIsNone(status["mission"])
                self.assertIn(level["number"], status["passed_levels"])

    def test_wrong_answers(self):
        for level in LEVELS:
            game = self.start(level)
            for index, mission in enumerate(level["missions"]):
                check = mission["check"]
                if check["type"] == "choice":
                    letters = "abcdefgh"[: len(check["options"])]
                    wrong = [letter for letter in letters if letter != check["accept"]]
                elif check["type"] == "answer":
                    wrong = WRONG_ANSWERS[mission["title"]]
                else:
                    wrong = ["a", "yes"]
                for text in wrong:
                    with self.subTest(name_of(level, index, mission), answer=text):
                        game.input(f"answer {text}")
                        self.assert_on_mission(game, index + 1, "a wrong answer passed")
                for line in mission["solution"]:
                    game.input(line)

    def test_harmless_commands_pass_nothing(self):
        for level in LEVELS:
            game = self.start(level)
            for index, mission in enumerate(level["missions"]):
                with self.subTest(name_of(level, index, mission)):
                    for line in ("pwd", "hostname", "ls"):
                        game.input(line)
                    self.assert_on_mission(game, index + 1, "passed without the task")
                for line in mission["solution"]:
                    game.input(line)


@unittest.skipUnless((ROOT / "game/engine.py").exists(), "needs the engine")
class MapTest(unittest.TestCase):
    def test_map_hides_addresses_until_the_level_is_passed(self):
        sys.path.insert(0, str(ROOT / "game"))
        from engine import Game
        levels = [json.loads((ROOT / f"game/levels/level-{n}.json").read_text()) for n in (1, 2, 3)]
        game = Game(levels)
        self.assertNotIn("192.168.1.", game.input("map"))
        for mission in levels[0]["missions"]:
            for line in mission["solution"]:
                game.input(line)
        self.assertIn("192.168.1.10", game.input("map"))


if __name__ == "__main__":
    unittest.main()
