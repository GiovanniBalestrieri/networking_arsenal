#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
#
# List DHCP servers on this cable. More than one usually means a second router
# is wrongly connected by a LAN port. Usage: sudo dhcp-servers.sh [IFACE]
cd "$(dirname "$0")/../.." || exit 64
. lib/common.sh
pick_iface "$1"
need nmap
[[ $EUID == 0 ]] || die "Run with sudo"
nmap --script broadcast-dhcp-discover --script-args broadcast-dhcp-discover.timeout=10 -e "$IFACE"
