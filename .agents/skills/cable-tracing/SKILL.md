---
name: cable-tracing
description: Work out which switch port or wall socket an Ethernet cable connects to. Use when someone needs to identify, map or label cables in a building.
---

# Trace a cable

Run the commands from the repository root. The laptop stays at one end and a
person works at the other.

## Without sudo

Tell the user to unplug the candidate cables at the switch one at a time, then:

```bash
timeout 120 ./diagnostics/ethernet/cable-watch.sh
```

The script runs until stopped, so always use `timeout`. Exit code 124 means the
time ran out, which is normal. `link DOWN` followed by `link UP` marks the cable
the person unplugged at that moment. Match the printed time with their report.

## With sudo

Ask the user to run these in their own terminal:

```bash
sudo ./diagnostics/ethernet/switch-id.sh          # names the switch and port, on managed switches
sudo ./diagnostics/ethernet/port-blink.sh eth0 5  # blinks the port LED; cuts the link each time
```

## Record the result

```bash
./diagnostics/ethernet/netcheck.sh -l "Riser, floor 2"
```

This appends a row to `logs/cables.csv`. Warn the user never to join two
switches with two cables, since a loop can take the network down.
