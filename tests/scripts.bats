#!/usr/bin/env bats
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
#
# Card detection, cable-watch.sh and the argument checks of the sudo scripts.

setup() { load helper; common_setup; }
teardown() { common_teardown; }

@test "detection skips Wi-Fi and virtual cards" {
  fake_card awifi 1
  mkdir "$SYS_NET/awifi/device" "$SYS_NET/awifi/wireless"
  fake_card bridge0 1
  . lib/common.sh
  [ "$(wired_iface)" = eth0 ]
}

@test "detection fails when there is no wired card" {
  rm -r "$SYS_NET/eth0"
  run ./diagnostics/ethernet/netcheck.sh
  [ "$status" -eq 64 ]
  [[ $output == *"No wired card"* ]]
}

@test "an unknown card name is rejected" {
  run ./diagnostics/ethernet/netcheck.sh -i nope0
  [ "$status" -eq 64 ]
}

@test "cable-watch reports a link that drops" {
  (sleep 1; echo 0 > "$SYS_NET/eth0/carrier") &
  run timeout 3 ./diagnostics/ethernet/cable-watch.sh
  [[ $output == *"link UP 1000"*"link DOWN"* ]]
}

@test "port-blink rejects a bad count" {
  run ./diagnostics/ethernet/port-blink.sh eth0 abc
  [ "$status" -eq 64 ]
  [[ $output == *"must be a number"* ]]
}

@test "scripts that need root refuse a normal user" {
  [ "$EUID" -ne 0 ] || skip "running as root"
  for s in port-blink switch-id dhcp-servers; do
    run "./diagnostics/ethernet/$s.sh" eth0
    [ "$status" -eq 64 ]
  done
}
