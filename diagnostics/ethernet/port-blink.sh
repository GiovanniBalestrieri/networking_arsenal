#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
#
# Drop and restore the link in a slow rhythm so you can spot the blinking LED
# on the far switch. Interrupts this port. Usage: sudo port-blink.sh [IFACE] [COUNT]
cd "$(dirname "$0")/../.." || exit 64
. lib/common.sh
pick_iface "$1"
N_BLINK=${2:-10}
[[ $N_BLINK =~ ^[0-9]+$ ]] || die "COUNT must be a number"
[[ $EUID == 0 ]] || die "Run with sudo"
# Leave the port up on any exit, including Ctrl+C.
trap 'ip link set "$IFACE" up' EXIT
trap 'exit 130' INT TERM
for ((i = 1; i <= N_BLINK; i++)); do
  echo "$i/$N_BLINK: LED off 3 s, then on 5 s"
  ip link set "$IFACE" down; sleep 3
  ip link set "$IFACE" up; sleep 5
done
