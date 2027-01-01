#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright 2027 Giovanni Balestrieri and contributors
#
# Install the tools used here, plus handy Kali network tools (Kali/Debian/Ubuntu).
set -e
sudo apt-get update
sudo apt-get install -y iputils-ping iproute2 network-manager curl dnsutils ethtool \
  tcpdump nmap arp-scan netdiscover lldpd mtr-tiny traceroute iperf3
