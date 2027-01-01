# Ethernet diagnostics

Test wall sockets and trace cables. Run the commands from the repository root.

| Script | Purpose | Root |
|---|---|:---:|
| `nosudo-debug.sh` | Report the link, address, gateway, routers and nearby devices | No |
| `netcheck.sh` | Test the cable for internet access | No |
| `cable-watch.sh` | Beep when the link goes up or down | No |
| `lan-scan.sh` | List devices; root adds MAC address and vendor | Optional |
| `port-blink.sh` | Blink the LED of your port on the switch | Yes |
| `switch-id.sh` | Show the switch name and port (managed switches) | Yes |
| `dhcp-servers.sh` | List the DHCP servers on the cable | Yes |

The scripts pick the first wired card. To choose another, use `-i eth1` with
`netcheck.sh` and `nosudo-debug.sh`, or pass the name as the first argument to
the other scripts. List your cards with `ip -br link`.

`port-blink.sh` cuts the link on your port for 3 seconds at a time.

`netcheck.sh` needs `curl` and `dig`. Its `-d` option asks NetworkManager for a
temporary profile. Desktop sessions allow this in most setups; over SSH,
NetworkManager may refuse or ask for a password.

## Testing a socket

| Option | Effect |
|---|---|
| `-d` | Request an address by DHCP, then restore your network profile |
| `-i IFACE` | Use this network card |
| `-l LABEL` | Append the result to `logs/cables.csv` under this name |
| `-h` | Show help |

Use `-d` for wall sockets. A laptop with a fixed address from another network
reports no internet on a good cable. The script sends its tests through the
wired card, so you can leave Wi-Fi on.

| Exit code | Result | Check next |
|:---:|---|---|
| 0 | Internet works | |
| 1 | No link | Cable, patch panel, power on the far device |
| 2 | No address | Connection between the switch and the router |
| 3 | No gateway | Run again with `-d`; look for a second DHCP server |
| 4 | Router reached, no internet | The router's WAN line |
| 5 | DNS or web problem | Login page, filter, DNS settings |
| 64 | Usage or setup error | The message on screen |

## Tracing a cable

1. Plug the laptop into a LAN port on the main router and run
   `./diagnostics/ethernet/netcheck.sh -d`. If this fails, fix the router or its line first.
2. Repeat the test on the switch next to the router.
3. Go to the far end of the cable, plug in the laptop and run
   `./diagnostics/ethernet/cable-watch.sh`. Ask a colleague to unplug cables at the switch one at a
   time. The laptop beeps when they pull yours.
4. Label both ends, then run `./diagnostics/ethernet/netcheck.sh -d -l "Riser, floor 2"`.
5. Connect the cable to the floor switch and test each desk socket.

> [!WARNING]
> Use one cable between any two switches. A second one can create a loop and
> take the network down.

If you add a Wi-Fi router, set it to access point mode or connect its WAN port.
Two routers joined by their LAN ports can hand out conflicting addresses;
`sudo ./diagnostics/ethernet/dhcp-servers.sh` lists both.
