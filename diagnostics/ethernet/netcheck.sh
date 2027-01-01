#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
#
# Test the wired port for internet access and ignore Wi-Fi.
#
# Exit codes:
#   0   internet works        3   no gateway
#   1   no link               4   router reached, no internet
#   2   no address            5   DNS or web problem
#   64  usage or setup error
cd "$(dirname "$0")/../.." || exit 64
. lib/common.sh

usage() {
  cat <<'U'
Usage: netcheck.sh [-d] [-i IFACE] [-l LABEL]
  -d  ask the network for an address (DHCP) with a temporary profile, then
      restore the previous one. Recommended when testing wall sockets.
  -i  interface (default: first wired card)
  -l  name of the socket/cable; result is appended to logs/cables.csv
U
}
DHCP=0 LABEL='' ARG_IF=''
while getopts 'di:l:h' o; do
  case $o in
    d) DHCP=1 ;; i) ARG_IF=$OPTARG ;; l) LABEL=$OPTARG ;;
    h) usage; exit 0 ;; *) usage; exit 64 ;;
  esac
done
pick_iface "$ARG_IF"
need ping; need curl; need dig

TMP="netcheck-$$" OLD='' TEMP_ACTIVE=0 IP='' GW='' SPEED=''
# Delete the temporary profile and reactivate the one that was in use.
# Runs on exit, including after Ctrl+C.
# shellcheck disable=SC2317,SC2329  # called by the trap below
restore() {
  ((TEMP_ACTIVE)) || return
  TEMP_ACTIVE=0
  nmcli con delete "$TMP" >/dev/null 2>&1
  [[ -n $OLD ]] || return
  if nmcli --wait 15 con up uuid "$OLD" ifname "$IFACE" >/dev/null 2>&1; then
    info "Previous network profile restored"
  else
    warn "Previous profile not active. Restore with: nmcli con up uuid $OLD"
  fi
}
trap restore EXIT
trap 'exit 130' INT TERM

# Print the result, append it to the log when -l is set, and exit.
# Arguments: exit code, message
finish() {
  echo; echo "${B}RESULT: $2${N}"
  if [[ -n $LABEL ]]; then
    mkdir -p logs
    [[ -e logs/cables.csv ]] || echo 'time,label,code,speed_mbps,ip,gateway,result' > logs/cables.csv
    echo "$(date -Is),\"${LABEL//\"/\"\"}\",$1,$SPEED,$IP,$GW,\"$2\"" >> logs/cables.csv
    info "Saved to logs/cables.csv"
  fi
  exit "$1"
}

# 1. Physical link
echo "${B}Testing $IFACE${N}"
has_link || finish 1 "No link: cable dead, unplugged at the far end, or the far device is off"
SPEED=$(cat "$SYS_NET/$IFACE/speed" 2>/dev/null)
[[ $SPEED =~ ^[0-9]+$ ]] || SPEED=''
ok "Link up${SPEED:+ at $SPEED Mb/s}"
[[ -z $SPEED ]] || ((SPEED >= 1000)) || warn "Below gigabit: old/100 Mb device at the far end, or damaged wire pairs"

# 2. Address
if ((DHCP)); then
  need nmcli
  OLD=$(nmcli -g GENERAL.CON-UUID device show "$IFACE" 2>/dev/null)
  info "Requesting an address by DHCP (up to 20 s)..."
  TEMP_ACTIVE=1
  # Lower metrics win, so 2000 leaves Wi-Fi as the main route during the test.
  nmcli con add save no type ethernet ifname "$IFACE" con-name "$TMP" autoconnect no \
    ipv4.method auto ipv4.may-fail no ipv4.dhcp-timeout 20 ipv4.route-metric 2000 \
    ipv6.method auto ipv6.route-metric 2000 >/dev/null || die "Could not create the temporary profile"
  nmcli --wait 30 con up "$TMP" >/dev/null 2>&1 ||
    finish 2 "Link but no DHCP answer: isolated switch, or router not reached"
fi

IP=$(ip -4 -o addr show dev "$IFACE" scope global | awk '{print $4; exit}')
[[ -n $IP ]] || finish 2 "Link but no IPv4 address. Try again with -d"
ok "Address $IP"

# 3. Gateway
GW=$(ip -4 route show default dev "$IFACE" | awk '{for(i=1;i<NF;i++) if($i=="via"){print $(i+1); exit}}')
if [[ -z $GW ]]; then
  ((DHCP)) && finish 3 "Address received but no gateway: DHCP server is not an internet router"
  finish 3 "No gateway (fixed address?). The cable may still be good: use -d"
fi
if ping -c2 -W2 -I "$IFACE" "$GW" >/dev/null 2>&1; then
  ok "Router $GW answers"
else
  warn "Router $GW does not answer ping (it may block it)"
fi
info "Router MAC: $(ip neigh show "$GW" dev "$IFACE" | grep -oE '([0-9a-f]{2}:){5}[0-9a-f]{2}' || echo unknown)"

# 4. Internet by IP address, with no DNS involved
NET=0
for h in 8.8.8.8 1.1.1.1; do
  if ping -c2 -W2 -I "$IFACE" "$h" >/dev/null 2>&1; then ok "Internet: $h answers"; NET=1; else bad "$h does not answer"; fi
done

# 5. DNS and web. This Google address returns an empty HTTP 204; a login page
# returns something else. --resolve makes curl use the address found through
# the cable, since the system resolver may answer through Wi-Fi.
HOST=connectivitycheck.gstatic.com WEB=000 ADDR=''
for s in $(nmcli -g IP4.DNS device show "$IFACE" 2>/dev/null | tr '|' ' ') "$GW"; do
  ADDR=$(dig +short +time=2 +tries=1 -b "${IP%/*}" "@$s" "$HOST" A 2>/dev/null | grep -m1 -E '^[0-9.]+$')
  [[ -n $ADDR ]] && { ok "DNS works ($s)"; break; }
done
if [[ -n $ADDR ]]; then
  WEB=$(curl -s -o /dev/null -m 6 --noproxy '*' --interface "$IFACE" \
    --resolve "$HOST:80:$ADDR" -w '%{http_code}' "http://$HOST/generate_204")
else
  bad "DNS does not work"
fi
[[ $WEB == 204 ]] && { ok "Web works"; finish 0 "INTERNET WORKS on this cable"; }
[[ $WEB != 000 ]] && finish 5 "Web is intercepted (HTTP $WEB): login page or filter"
((NET)) && finish 5 "Internet reachable, but DNS or web fails"
finish 4 "Router reached but no internet: check the router's line/WAN"
