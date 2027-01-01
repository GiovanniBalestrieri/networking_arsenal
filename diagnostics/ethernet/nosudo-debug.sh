#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
#
# Report on the wired network without sudo, a password or extra packages.
# Needs only bash, ip and ping; nmcli adds the DHCP details when present.
# Reads the current settings and changes nothing.
#
# Exit codes: 0 report finished, 64 usage or setup error
cd "$(dirname "$0")/../.." || exit 64
. lib/common.sh

usage() {
  cat <<'U'
Usage: nosudo-debug.sh [-q] [-i IFACE]
  -q  quick: skip the search for other devices
  -i  interface (default: first wired card)
U
}
QUICK=0 ARG_IF=''
while getopts 'qi:h' o; do
  case $o in
    q) QUICK=1 ;; i) ARG_IF=$OPTARG ;;
    h) usage; exit 0 ;; *) usage; exit 64 ;;
  esac
done
pick_iface "$ARG_IF"
need ip; need ping
title() { echo; echo "${B}$*${N}"; }

title "Link ($IFACE)"
if ! has_link; then
  bad "No link: check the cable, the patch panel and the far device"
  exit 0
fi
ok "Link up, speed $(cat "$SYS_NET/$IFACE/speed" 2>/dev/null || echo unknown) Mb/s"
# Growing error counts point to a bad cable or connector.
info "Receive errors: $(cat "$SYS_NET/$IFACE/statistics/rx_errors" 2>/dev/null || echo unknown)"

title "Address"
IP=$(ip -4 -o addr show dev "$IFACE" scope global | awk '{print $4; exit}')
GW=$(ip -4 route show default dev "$IFACE" | awk '{for(i=1;i<NF;i++) if($i=="via"){print $(i+1); exit}}')
if [[ -n $IP ]]; then ok "Address $IP"; else warn "No IPv4 address"; fi
if [[ -n $GW ]]; then ok "Gateway $GW"; else warn "No gateway. Run netcheck.sh -d to try DHCP"; fi
if command -v nmcli >/dev/null; then
  nmcli -f DHCP4 device show "$IFACE" 2>/dev/null |
    grep -E 'dhcp_server_identifier|domain_name_servers|dhcp_lease_time' | sed 's/^[^ ]* */  /'
fi

title "Reachability through $IFACE"
for h in $GW 8.8.8.8 1.1.1.1; do
  if ping -c2 -W2 -I "$IFACE" "$h" >/dev/null 2>&1; then ok "$h answers"; else bad "$h does not answer"; fi
done

title "IPv6 routers"
# ff02::2 is the "all routers" address. A reply exposes a router even when this
# laptop has an IPv4 address from another network.
ping -6 -c2 -W2 -I "$IFACE" ff02::2 >/dev/null 2>&1
ROUTERS=$(ip -6 neigh show dev "$IFACE" | grep -w router)
echo "${ROUTERS:-none seen}"

if ((!QUICK)) && [[ -n $IP ]]; then
  title "Devices near ${IP%/*}"
  # The pings make the kernel look up each MAC address, so devices that block
  # ping still show up in the neighbour table. Limited to the local /24.
  NET=${IP%.*}
  for i in {1..254}; do
    ping -c1 -W1 -I "$IFACE" "$NET.$i" >/dev/null 2>&1 &
  done
  wait
  DEVICES=$(ip -4 neigh show dev "$IFACE" | awk '/lladdr/ && !/FAILED/ {
    for (i = 1; i < NF; i++) if ($i == "lladdr") printf "%-16s %s\n", $1, $(i + 1) }' | sort -V)
  echo "${DEVICES:-none found}"
fi
exit 0
