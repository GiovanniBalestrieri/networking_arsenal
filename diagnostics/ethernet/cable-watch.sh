#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
#
# Beep and print when the link changes. Leave running while someone plugs or
# unplugs cables at the other end. Usage: cable-watch.sh [IFACE]
cd "$(dirname "$0")/../.." || exit 64
. lib/common.sh
pick_iface "$1"
echo "Watching $IFACE (Ctrl+C to stop)"
# Poll the link state and print only the changes.
last=''
while :; do
  if has_link; then now="UP $(cat "$SYS_NET/$IFACE/speed") Mb/s"; else now=DOWN; fi
  if [[ $now != "$last" ]]; then
    printf '%s  ' "$(date +%T)"
    if [[ $now == DOWN ]]; then bad "link DOWN"; printf '\a'; else ok "link $now"; printf '\a\a'; fi
    last=$now
  fi
  sleep 0.3
done
