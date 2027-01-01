#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
#
# Wait for an LLDP/CDP announcement naming the switch and port at the far end.
# Only managed switches send these. Usage: sudo switch-id.sh [IFACE]
cd "$(dirname "$0")/../.." || exit 64
. lib/common.sh
pick_iface "$1"
need tcpdump
[[ $EUID == 0 ]] || die "Run with sudo"
has_link || die "No link on $IFACE"
info "Listening up to 65 s..."
# 0x88cc is LLDP; the second match is CDP, the Cisco equivalent. Switches announce
# every 30 to 60 s, which sets the 65 s limit.
timeout 65 tcpdump -i "$IFACE" -nn -v -s 1500 -c 1 \
  'ether proto 0x88cc or (ether dst 01:00:0c:cc:cc:cc and ether[20:2] == 0x2000)' 2>/dev/null
[[ $? == 124 ]] && warn "Nothing announced: probably an unmanaged switch"
exit 0
