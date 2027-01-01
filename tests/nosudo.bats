#!/usr/bin/env bats
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
#
# nosudo-debug.sh must work for a normal user and leave the settings alone.

setup() { load helper; common_setup; }
teardown() { common_teardown; }

@test "reports the address, gateway and neighbours" {
  run ./diagnostics/ethernet/nosudo-debug.sh
  [ "$status" -eq 0 ]
  [[ $output == *"Address 192.168.1.5/24"* ]]
  [[ $output == *"Gateway 192.168.1.1"* ]]
  [[ $output == *"02:00:00:00:00:01"* ]]
}

@test "stops after the link check when the cable is dead" {
  echo 0 > "$SYS_NET/eth0/carrier"
  run ./diagnostics/ethernet/nosudo-debug.sh
  [ "$status" -eq 0 ]
  [[ $output == *"No link"* ]]
  [ ! -s "$CALLS" ]
}

@test "-q skips the device search" {
  run ./diagnostics/ethernet/nosudo-debug.sh -q
  [ "$status" -eq 0 ]
  [[ $output != *"Devices near"* ]]
  [ "$(grep -c '^ping' "$CALLS")" -lt 10 ]
}

@test "never changes a network profile" {
  run ./diagnostics/ethernet/nosudo-debug.sh -q
  run grep -E 'con (add|up|delete)' "$CALLS"
  [ "$status" -eq 1 ]
}

@test "the no-sudo scripts do not call sudo" {
  run grep -nE '^[^#]*\bsudo +[a-z.]' diagnostics/ethernet/{nosudo-debug,netcheck,cable-watch,lan-scan}.sh diagnostics/wireless/*.sh
  [ "$status" -eq 1 ]
}
