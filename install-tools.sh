#!/usr/bin/env bash
# Install the tools used here, plus handy Kali network tools (Kali/Debian/Ubuntu).
set -e
sudo apt-get update
sudo apt-get install -y iputils-ping iproute2 network-manager curl dnsutils ethtool \
  tcpdump nmap arp-scan netdiscover lldpd mtr-tiny traceroute iperf3
