#!/usr/bin/env bats
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
#
# One test per exit code, then profile handling and logging.

setup() { load helper; common_setup; }
teardown() { common_teardown; }

@test "exit 0 when internet, DNS and web work" {
  run ./diagnostics/ethernet/netcheck.sh
  [ "$status" -eq 0 ]
  [[ $output == *"INTERNET WORKS"* ]]
}

@test "exit 1 without a link" {
  echo 0 > "$SYS_NET/eth0/carrier"
  run ./diagnostics/ethernet/netcheck.sh
  [ "$status" -eq 1 ]
}

@test "exit 2 without an address" {
  MOCK_IP='' run ./diagnostics/ethernet/netcheck.sh
  [ "$status" -eq 2 ]
}

@test "exit 2 when DHCP does not answer, and the old profile returns" {
  MOCK_DHCP=fail run ./diagnostics/ethernet/netcheck.sh -d
  [ "$status" -eq 2 ]
  grep -q 'con delete netcheck-' "$CALLS"
  grep -q 'con up uuid old-uuid' "$CALLS"
}

@test "exit 3 without a gateway suggests -d" {
  MOCK_GW='' run ./diagnostics/ethernet/netcheck.sh
  [ "$status" -eq 3 ]
  [[ $output == *"use -d"* ]]
}

@test "exit 4 when only the router answers" {
  MOCK_ALIVE=192.168.1.1 MOCK_DNS='' run ./diagnostics/ethernet/netcheck.sh
  [ "$status" -eq 4 ]
}

@test "exit 5 when DNS fails" {
  MOCK_DNS='' run ./diagnostics/ethernet/netcheck.sh
  [ "$status" -eq 5 ]
}

@test "exit 5 behind a login page" {
  MOCK_HTTP=302 run ./diagnostics/ethernet/netcheck.sh
  [ "$status" -eq 5 ]
  [[ $output == *"HTTP 302"* ]]
}

@test "exit 0 when ping is blocked but web works" {
  MOCK_ALIVE='' run ./diagnostics/ethernet/netcheck.sh
  [ "$status" -eq 0 ]
}

@test "exit 64 on an unknown option" {
  run ./diagnostics/ethernet/netcheck.sh -z
  [ "$status" -eq 64 ]
}

@test "every ping and web request is bound to the wired card" {
  run ./diagnostics/ethernet/netcheck.sh
  grep -q '^ping' "$CALLS"
  grep -q '^curl' "$CALLS"
  run grep -vE '^nmcli|-I eth0|--interface eth0' "$CALLS"
  [ -z "$output" ]
}

@test "-d restores the old profile after a good test" {
  run ./diagnostics/ethernet/netcheck.sh -d
  [ "$status" -eq 0 ]
  grep -q 'con delete netcheck-' "$CALLS"
  grep -q 'con up uuid old-uuid' "$CALLS"
}

@test "without -d no profile changes" {
  run ./diagnostics/ethernet/netcheck.sh
  run grep -E 'con (add|up|delete)' "$CALLS"
  [ "$status" -eq 1 ]
}

@test "a 100 Mb/s link gives a warning" {
  echo 100 > "$SYS_NET/eth0/speed"
  run ./diagnostics/ethernet/netcheck.sh
  [[ $output == *"Below gigabit"* ]]
}

@test "-l writes one header and one row per test" {
  ./diagnostics/ethernet/netcheck.sh -l 'desk "3"'
  ./diagnostics/ethernet/netcheck.sh -l 'desk 4'
  [ "$(wc -l < logs/cables.csv)" -eq 3 ]
  grep -qF '"desk ""3""",0,1000,192.168.1.5/24,192.168.1.1' logs/cables.csv
}
