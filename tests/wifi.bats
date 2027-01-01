#!/usr/bin/env bats
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
#
# One test per result of wifi-check.sh.

setup() {
  load helper
  common_setup
  fake_card wlan0 1
  mkdir "$SYS_NET/wlan0/wireless"
  export MOCK_WIFI=$'*:1:85:WPA2\n :1:40:WPA2\n :6:30:WPA3' MOCK_LOSS=0
}
teardown() { common_teardown; }

CHECK=./diagnostics/wireless/wifi-check.sh

@test "wifi: exit 0 when healthy, and counts the shared channel" {
  run $CHECK
  [ "$status" -eq 0 ]
  [[ $output == *"Channel 1, shared with 1 other"* ]]
}

@test "wifi: exit 1 when not connected" {
  MOCK_WIFI=' :1:40:WPA2' run $CHECK
  [ "$status" -eq 1 ]
}

@test "wifi: exit 2 on a weak signal" {
  MOCK_WIFI='*:1:20:WPA2' run $CHECK
  [ "$status" -eq 2 ]
}

@test "wifi: exit 3 on packet loss" {
  MOCK_LOSS=30 run $CHECK
  [ "$status" -eq 3 ]
  [[ $output == *"30% packet loss"* ]]
}

@test "wifi: warns about open and outdated networks" {
  MOCK_WIFI='*:1:85:' run $CHECK
  [[ $output == *"Open network"* ]]
  MOCK_WIFI='*:1:85:WEP' run $CHECK
  [[ $output == *"outdated"* ]]
}

@test "wifi: exit 64 without a Wi-Fi card" {
  rm -r "$SYS_NET/wlan0"
  run $CHECK
  [ "$status" -eq 64 ]
}
