#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
#
# Play the networking game on a simulated network. Nothing reaches a real machine.
# Usage: ./play.sh [play | web [--port 8077] | status | do "LINE" [--json]]
#
# Exit codes: 0 done, 1 game error (such as a damaged save), 64 usage or setup error
cd "$(dirname "$0")" || exit 64
. lib/common.sh
need python3
exec python3 game/cli.py "$@"
