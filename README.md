# networking_arsenal

Small scripts to find out where a cable goes and whether it has internet.
They use standard tools found in Kali, Debian and Ubuntu. Use them only on
networks you administer.

| Script | Question it answers |
|---|---|
| `./netcheck.sh -d -l "P2 desk 3"` | Does this cable have internet? Saves the result under that label |
| `./cable-watch.sh` | Which cable is mine? Beeps when the link changes |
| `sudo ./port-blink.sh` | Which switch port is mine? Makes its LED blink |
| `sudo ./switch-id.sh` | What is the switch's name and port? (managed switches only) |
| `sudo ./dhcp-servers.sh` | Is there more than one router handing out addresses? |
| `sudo ./lan-scan.sh` | What devices are on this network? |
| `./install-tools.sh` | Installs everything needed |

## Why not just `ping 8.8.8.8`?

If Wi-Fi is on, the ping may leave through Wi-Fi and say nothing about the cable.
If the wired card has a fixed address, a good cable can look dead.
`netcheck.sh -d` tests only the wired card with a temporary DHCP profile, then
restores the previous profile.

## Tracing a building, step by step

1. **At the router:** plug the laptop into a LAN port and run `netcheck.sh -d`.
   If this fails, the problem is the router or its line, not the walls.
2. **At the switch** beside the router: repeat.
3. **Find the riser:** plug the laptop into the far end on the other floor and run
   `cable-watch.sh`. Have someone unplug the candidate at the switch: a beep means
   you found it. No link at all? Check both ends are patched in.
4. **At the far end:** run `netcheck.sh -d -l "riser"`.
5. **Connect the riser to the floor switch**, then test and label each desk.
6. An extra Wi-Fi router should be in access-point mode, or use its WAN port.
   Joining LAN to LAN with its DHCP server on causes address conflicts.

Never connect two cables between the same two switches: it can create a loop
that takes the whole network down.

## Reading the result

| Exit code | Meaning | Look at |
|---|---|---|
| 0 | Internet works | Done |
| 1 | No link | Cable, patching, far device power |
| 2 | Link, no address | Switch not connected back to the router |
| 3 | No gateway | Fixed address (use `-d`) or wrong DHCP server |
| 4 | Router, no internet | Router's line/WAN |
| 5 | DNS or web problem | Login page, filter, DNS settings |

Results stay in `logs/`, which git ignores.
