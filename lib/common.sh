# shellcheck shell=bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
#
# Shared helpers. Source this file; do not run it.

# Kernel view of the network cards. The tests point this at a fake tree.
SYS_NET=${SYS_NET:-/sys/class/net}

# Use colour on a terminal and plain text in pipes and log files.
# shellcheck disable=SC2034  # B is used by netcheck.sh
if [[ -t 1 ]]; then R=$'\e[31m' G=$'\e[32m' Y=$'\e[33m' B=$'\e[1m' N=$'\e[0m'; else R='' G='' Y='' B='' N=''; fi

# Status lines.
ok()   { echo "${G}[ OK ]${N} $*"; }
bad()  { echo "${R}[FAIL]${N} $*"; }
warn() { echo "${Y}[WARN]${N} $*"; }
info() { echo "[INFO] $*"; }

# Exit 64 marks a usage or setup error, separate from a network result.
die()  { bad "$*" >&2; exit 64; }
need() { command -v "$1" >/dev/null || die "Missing '$1'. Run ./install-tools.sh"; }

# Print the first physical Ethernet card. Virtual cards have no "device" entry,
# Wi-Fi cards have a "wireless" one, and type 1 means Ethernet.
wired_iface() {
  local p
  for p in "$SYS_NET"/*; do
    [[ -e $p/device && ! -d $p/wireless && $(cat "$p/type") == 1 ]] && { basename "$p"; return; }
  done
  return 1
}

# Set IFACE from the argument, or detect it when the argument is empty.
pick_iface() {
  IFACE=${1:-$(wired_iface)} || die "No wired card found. Pass its name (see: ip -br link)"
  [[ -e $SYS_NET/$IFACE ]] || die "No such interface: $IFACE"
}

# True when the card senses a powered device at the other end.
has_link() { [[ $(cat "$SYS_NET/$IFACE/carrier" 2>/dev/null) == 1 ]]; }
