# shellcheck shell=bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
#
# Build a healthy fake network. Each test then breaks one part of it.
common_setup() {
  # Work on a copy so tests cannot touch the real logs/ directory.
  # Bats 1.2 on Ubuntu 22.04 has no BATS_TEST_TMPDIR, so make the directory here.
  WORK=$(mktemp -d) || return 1
  cp -R "$BATS_TEST_DIRNAME/../"{lib,diagnostics} "$WORK/"
  cd "$WORK" || return 1

  export SYS_NET=$WORK/net CALLS=$WORK/calls
  fake_card lo 772
  fake_card eth0 1
  mkdir "$SYS_NET/eth0/device"
  : > "$CALLS"

  export PATH=$BATS_TEST_DIRNAME/mocks:$PATH
  export MOCK_IP=192.168.1.5/24 MOCK_GW=192.168.1.1 MOCK_DHCP=ok
  export MOCK_ALIVE='192.168.1.1 8.8.8.8 1.1.1.1' MOCK_DNS=192.0.2.10 MOCK_HTTP=204
}

common_teardown() {
  cd / && rm -rf "${WORK:?}"
}

# Arguments: name, hardware type
fake_card() {
  mkdir -p "$SYS_NET/$1"
  echo "$2" > "$SYS_NET/$1/type"
  echo 1 > "$SYS_NET/$1/carrier"
  echo 1000 > "$SYS_NET/$1/speed"
}
