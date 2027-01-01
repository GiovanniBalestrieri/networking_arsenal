#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
#
# Check the Wi-Fi connection: signal, security, channel and loss to the router.
# Needs no sudo and changes nothing.
#
# Exit codes:
#   0   healthy               2   weak signal
#   1   not connected         3   packets lost on the way to the router
#   64  usage or setup error
cd "$(dirname "$0")/../.." || exit 64
. lib/common.sh

usage() { echo "Usage: wifi-check.sh [-i IFACE]   (default: first Wi-Fi card)"; }
IFACE=''
while getopts 'i:h' o; do
  case $o in
    i) IFACE=$OPTARG ;; h) usage; exit 0 ;; *) usage; exit 64 ;;
  esac
done
need nmcli; need ping

if [[ -z $IFACE ]]; then
  for p in "$SYS_NET"/*; do
    [[ -d $p/wireless ]] && { IFACE=$(basename "$p"); break; }
  done
fi
[[ -n $IFACE && -d $SYS_NET/$IFACE/wireless ]] || die "No Wi-Fi card found"
echo "${B}Testing $IFACE${N}"

# One line per access point: in use, channel, signal, security.
LIST=$(nmcli -t -f IN-USE,CHAN,SIGNAL,SECURITY dev wifi list ifname "$IFACE" --rescan no 2>/dev/null)
IFS=: read -r _ CHAN SIGNAL SECURITY < <(grep -m1 '^\*' <<< "$LIST")
[[ -n $SIGNAL ]] || { bad "Not connected to a Wi-Fi network"; exit 1; }

CODE=0
if ((SIGNAL >= 50)); then
  ok "Signal $SIGNAL%"
else
  warn "Signal $SIGNAL%: move closer or add an access point"
  CODE=2
fi
case $SECURITY in
  '') warn "Open network: anyone nearby can join" ;;
  *WPA2* | *WPA3*) ok "Security $SECURITY" ;;
  *) warn "Security $SECURITY is outdated: change the router to WPA2 or WPA3" ;;
esac
# The list comes from the last scan, so it may miss networks.
info "Channel $CHAN, shared with $(($(cut -d: -f2 <<< "$LIST" | grep -cx "$CHAN") - 1)) other access points seen"

GW=$(ip -4 route show default dev "$IFACE" | awk '{for(i=1;i<NF;i++) if($i=="via"){print $(i+1); exit}}')
if [[ -z $GW ]]; then
  warn "No gateway on $IFACE"
  exit 3
fi
LOSS=$(ping -c10 -i 0.2 -W1 -I "$IFACE" "$GW" 2>/dev/null | grep -oE '[0-9.]+% packet loss')
if [[ $LOSS == "0% packet loss" ]]; then
  ok "Router $GW: no packet loss"
else
  bad "Router $GW: ${LOSS:-no answer}. It may also block ping"
  CODE=3
fi
exit "$CODE"
