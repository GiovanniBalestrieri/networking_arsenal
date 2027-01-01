# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
"""Each translation must be complete and playable with the shared solutions."""

import json
import re
import string
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "game"))
from engine import MESSAGES, Game  # noqa: E402

LEVELS = [json.loads((ROOT / f"game/levels/level-{n}.json").read_text(encoding="utf-8")) for n in (1, 2, 3)]
LANGS = sorted(p.name for p in (ROOT / "game/levels").iterdir() if p.is_dir())


def texts(lang):
    return [json.loads((ROOT / f"game/levels/{lang}/level-{n}.json").read_text(encoding="utf-8")) for n in (1, 2, 3)]


class TranslationTest(unittest.TestCase):
    def test_messages_have_the_same_keys_and_fields(self):
        def fields(text):
            return {name for _t, name, _s, _c in string.Formatter().parse(text) if name}
        for lang in LANGS:
            self.assertEqual(MESSAGES["en"].keys(), MESSAGES[lang].keys())
            for key, text in MESSAGES["en"].items():
                self.assertEqual(fields(text), fields(MESSAGES[lang][key]), (lang, key))

    def test_files_match_the_levels(self):
        for lang in LANGS:
            for level, text in zip(LEVELS, texts(lang)):
                self.assertTrue(set(text["labels"]) <= set(level["hosts"]))
                self.assertTrue((ROOT / text["lecture"]).is_file(), text["lecture"])
                self.assertEqual(len(level["missions"]), len(text["missions"]))
                for mission, words in zip(level["missions"], text["missions"]):
                    with self.subTest(lang=lang, mission=mission["title"]):
                        self.assertTrue(all(words[k].strip() for k in ("title", "task", "hint", "explain")))
                        self.assertEqual(len(mission["check"].get("options", [])), len(words.get("options", [])))
                        re.compile(words.get("accept_also", ""))
                        self.assertTrue("accept_also" not in words or mission["check"]["type"] == "answer")

    def test_solutions_pass_every_level(self):
        for lang in LANGS:
            game = Game(LEVELS, lang=lang, texts=texts(lang))
            for level in LEVELS:
                game.input(f"level {level['number']}")
                for mission in level["missions"]:
                    for line in mission["solution"]:
                        game.input(line)
            self.assertTrue(game.status()["course_complete"])
            self.assertEqual(game.status()["mistakes"], 0)

    def test_italian_answers(self):
        cases = [(1, 8, "porta 22"), (2, 3, "il backend"), (2, 5, "la memoria"), (2, 8, "porta 23"), (3, 3, "due"), (3, 10, "il portatile")]
        for level, number, answer in cases:
            save = Game(LEVELS).state | {"level": level, "mission": number - 1}
            game = Game(LEVELS, save=save, lang="it", texts=texts("it"))
            self.assertIn("SUPERATA", game.input(f"answer {answer}"), answer)

    def test_progress_survives_a_language_change(self):
        game = Game(LEVELS, lang="it", texts=texts("it"))
        game.input("answer 192.168.1.10")
        self.assertEqual(Game(LEVELS, save=game.state).status()["mission"]["number"], 2)


if __name__ == "__main__":
    unittest.main()
