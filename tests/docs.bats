#!/usr/bin/env bats
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
#
# Links and script paths in the documentation must exist.

@test "docs: local links and images resolve" {
  cd "$BATS_TEST_DIRNAME/.."
  broken=''
  while IFS=: read -r file link; do
    link=${link#*](}; link=${link%)}; link=${link%%#*}
    [[ -z $link || $link == http* || -e $(dirname "$file")/$link ]] || broken+="$file: $link"$'\n'
  done < <(grep -roE --include='*.md' '\]\([^)]+\)' .)
  echo "$broken"
  [ -z "$broken" ]
}

@test "docs: script paths exist" {
  cd "$BATS_TEST_DIRNAME/.."
  for path in $(grep -rhoE --include='*.md' '\./[a-z/-]+\.sh' . | sort -u); do
    echo "$path"
    [ -x "$path" ]
  done
}
