#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
#
# List devices on the wired network; sudo also shows MAC and manufacturer.
# Usage: sudo lan-scan.sh [IFACE] [SUBNET]
cd "$(dirname "$0")/../.." || exit 64
. lib/common.sh
pick_iface "$1"
need nmap
SUBNET=${2:-$(ip -4 -o addr show dev "$IFACE" scope global | awk '{print $4; exit}')}
[[ -n $SUBNET ]] || die "No address on $IFACE. Pass a subnet, e.g. 192.168.1.0/24"
nmap -sn -n -e "$IFACE" "$SUBNET"
