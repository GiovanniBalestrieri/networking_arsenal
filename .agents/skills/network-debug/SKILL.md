---
name: network-debug
description: Find out why a wired network or wall socket has no internet. Use for "no internet", "is this cable working", missing addresses, gateway, DNS or DHCP problems on a Linux laptop.
---

# Debug a wired network

Run the commands from the repository root. Confirm that the user administers the
network or may test it.

## 1. Read the current state

```bash
./diagnostics/ethernet/nosudo-debug.sh -q
```

It needs no password and changes nothing. Do not judge a cable with a plain
`ping 8.8.8.8`, because Wi-Fi may answer.

## 2. Test for internet

If step 1 shows no gateway or an unexpected address, explain that `-d` replaces
the wired profile for the test and restores it. After the user agrees:

```bash
./diagnostics/ethernet/netcheck.sh -d -l "Floor 2, desk 3"; echo "exit=$?"
```

## 3. Act on the exit code

| Code | Meaning | Next step |
|:---:|---|---|
| 0 | Internet works | Move to the next socket |
| 1 | No link | Check both ends and the power of the far device |
| 2 | No address | Test at the switch, then at the router |
| 3 | No gateway | Use `-d`; then `sudo ./diagnostics/ethernet/dhcp-servers.sh` |
| 4 | No internet past the router | Check the router's WAN line |
| 5 | DNS or web problem | Look for a login page or filter |
| 64 | Setup error | Read the message; a package may be missing |

## 4. Look deeper

```bash
./diagnostics/ethernet/nosudo-debug.sh                      # adds nearby devices
./diagnostics/ethernet/lan-scan.sh eth0 192.168.1.0/24      # needs nmap
tail -n 5 logs/cables.csv              # earlier results
```

Ask the user to run `sudo` commands in their own terminal and paste the output.

## Report

State the socket, the result, the evidence and one next step. Separate what the
output shows from what you infer: a 100 Mb/s link can mean an old switch or a
damaged cable.
