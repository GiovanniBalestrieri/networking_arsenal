# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
"""Terminal front end and local web server of the learning game.

Usage:
  cli.py [play]                 play in the terminal
  cli.py web [--port 8077]      serve the browser version on 127.0.0.1
  cli.py status                 current mission as JSON
  cli.py do "LINE" [--json]     run one line and save the progress

Progress is saved in $ARSENAL_SAVE, else in
${XDG_DATA_HOME:-~/.local/share}/networking_arsenal/progress.json.
The language follows --lang, then $ARSENAL_LANG, then the system locale.
$ARSENAL_LEVELS may point to another folder of level-N.json files.

Exit codes: 0 done, 1 game error (such as a damaged save), 64 usage error
"""

import sys

if sys.version_info < (3, 10):
    sys.exit("The game needs Python 3.10 or later.")

import argparse
import functools
import http.server
import json
import os
import re
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(GAME_DIR))
# Keep __pycache__ out of the served folder and the checkout.
sys.dont_write_bytecode = True

from engine import Game  # noqa: E402

TEXT = {
    "en": {"start": "Networking arsenal: the game. Everything runs on a simulated network.",
           "help": "Type help for the commands and quit to leave.", "back": "Welcome back.",
           "saved": "Progress saved. Type ./play.sh to continue later."},
    "it": {"start": "Networking arsenal: il gioco. Tutto avviene su una rete simulata.",
           "help": "Scrivi help per i comandi e quit per uscire.", "back": "Bentornato.",
           "saved": "Progressi salvati. Scrivi ./play.sh per continuare più tardi."},
}


class GameError(Exception):
    """A problem to report in one line, without a traceback."""


def save_path():
    if os.environ.get("ARSENAL_SAVE"):
        return Path(os.environ["ARSENAL_SAVE"]).expanduser()
    data = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
    return Path(data) / "networking_arsenal" / "progress.json"


def system_language():
    names = ("ARSENAL_LANG", "LC_ALL", "LC_MESSAGES", "LANG")
    value = next((os.environ[n] for n in names if os.environ.get(n)), "")
    return value[:2].lower() if value[:2].lower() in TEXT else "en"


def load_texts(lang, levels):
    """Return the translations, or None when the levels have none."""
    folder = Path(os.environ.get("ARSENAL_LEVELS") or GAME_DIR / "levels") / lang
    if lang == "en" or not folder.is_dir():
        return None
    try:
        return [json.loads((folder / f"level-{level['number']}.json").read_text(encoding="utf-8"))
                for level in levels]
    except (OSError, ValueError) as exc:
        raise GameError(f"Cannot read the translation in {folder}: {exc}") from None


def load_levels():
    folder = Path(os.environ.get("ARSENAL_LEVELS") or GAME_DIR / "levels")
    files = sorted(folder.glob("level-*.json"), key=lambda p: int(re.sub(r"\D", "", p.stem) or 0))
    if not files:
        raise GameError(f"No level files found in {folder}.")
    levels = []
    for path in files:
        try:
            levels.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            raise GameError(f"Cannot read the level file {path}: {exc}") from None
    return levels


def open_game(lang):
    """Return (game, resumed)."""
    levels = load_levels()
    texts = load_texts(lang, levels)
    path = save_path()
    save = None
    if path.exists():
        try:
            save = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise GameError(damaged(path, exc)) from None
    try:
        return Game(levels, save=save, lang=lang, texts=texts), save is not None
    except ValueError as exc:
        if save is None:
            raise GameError(f"The level files cannot be played: {exc}") from None
        raise GameError(damaged(path, exc)) from None


def damaged(path, reason):
    return (f"The saved progress in {path} is damaged ({reason}).\n"
            "Rename or delete that file to start again, or set ARSENAL_SAVE to use another file.")


def write_save(game):
    path = save_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(game.state), encoding="utf-8")
        os.replace(tmp, path)
    except OSError as exc:
        raise GameError(f"Cannot save the progress in {path}: {exc}") from None


# ---------------------------------------------------------------- play


def colours_on():
    return sys.stdout.isatty() and not os.environ.get("NO_COLOR")


def paint(text, on):
    if not on:
        return text
    rules = [(r"^\[ OK \]", "32"), (r"^\[FAIL\]", "31"), (r"^\[WARN\]", "33"),
             (r"^((PASSED|SUPERATA): .*|(CONGRATS|COMPLIMENTI)! .*)$", "1;32"), (r"^((Mission|Missione) \d+/\d+: .*|(Level|Livello) \d+: .*)$", "1"),
             (r"^(Hint|Suggerimento): ", "36"), (r"^(Not quite|Non ancora)\..*$", "33")]
    for pattern, code in rules:
        text = re.sub(pattern, lambda m, c=code: f"\033[{c}m{m.group(0)}\033[0m", text, flags=re.M)
    return text


def play(lang):
    text = TEXT[lang]
    game, resumed = open_game(lang)
    on = colours_on()
    try:
        import readline  # noqa: F401  gives input() line editing and history
    except ImportError:
        pass
    print(text["start"])
    print(text["help"] + "\n")
    if resumed:
        print(paint(text["back"] + "\n\n" + game.input("mission"), on))
    else:
        print(paint(game.welcome(), on))
    while True:
        prompt = game.status()["prompt"]
        if on:
            # \001 and \002 tell readline that the colour codes take no space.
            prompt = f"\001\033[1;34m\002{prompt}\001\033[0m\002"
        try:
            line = input(prompt)
        except EOFError:
            print()
            break
        except KeyboardInterrupt:
            print("^C")
            continue
        if line.strip() == "quit":
            break
        output = game.input(line)
        write_save(game)
        if output:
            print(paint(output, on))
    print(text["saved"])


# ---------------------------------------------------------------- web


class GameHandler(http.server.SimpleHTTPRequestHandler):
    """Serves the game folder only; / leads to the browser front end."""

    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".py": "text/plain", ".json": "application/json", ".js": "text/javascript"}

    def do_GET(self):
        if self.path.split("?")[0] in ("/", "/index.html"):
            self.send_response(302)
            self.send_header("Location", "/web/")
            self.end_headers()
            return
        super().do_GET()

    def list_directory(self, path):
        self.send_error(404, "Not found")
        return None

    def log_message(self, fmt, *args):
        pass


def web(port):
    if not 1 <= port <= 65535:
        raise GameError("The port must be between 1 and 65535.")
    handler = functools.partial(GameHandler, directory=str(GAME_DIR))
    try:
        server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    except OSError as exc:
        raise GameError(f"Cannot use port {port}: {exc.strerror or exc}. Try --port with another number.") from None
    print(f"Open http://127.0.0.1:{port}/ in your browser. Press Ctrl+C to stop.")
    print("The server answers this computer only.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()


# ---------------------------------------------------------------- main


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(64, f"{self.prog}: {message}\n")


def main(argv=None):
    parser = Parser(prog="play.sh", description="Learn networking on a simulated network.")
    parser.add_argument("--lang", choices=sorted(TEXT), default=system_language(), help="language of the game")
    sub = parser.add_subparsers(dest="mode")
    sub.add_parser("play", help="play in the terminal (default)")
    web_mode = sub.add_parser("web", help="play in the browser, on this computer")
    web_mode.add_argument("--port", type=int, default=8077)
    sub.add_parser("status", help="print the current mission as JSON")
    do = sub.add_parser("do", help="run one line and save the progress")
    do.add_argument("line")
    do.add_argument("--json", action="store_true", help="print output and status as JSON")
    args = parser.parse_args(argv)
    try:
        if args.mode in (None, "play"):
            play(args.lang)
        elif args.mode == "web":
            web(args.port)
        elif args.mode == "status":
            game, _resumed = open_game(args.lang)
            print(json.dumps(game.status(), indent=2))
        else:
            game, _resumed = open_game(args.lang)
            output = game.input(args.line)
            write_save(game)
            if args.json:
                print(json.dumps({"output": output, "status": game.status()}, indent=2))
            elif output:
                print(output)
    except GameError as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
