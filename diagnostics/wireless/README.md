# Wireless diagnostics

Check your Wi-Fi connection without sudo. Run it from the repository root:

```bash
./diagnostics/wireless/wifi-check.sh
```

```text
Testing wlan0
[ OK ] Signal 85%
[ OK ] Security WPA2
[INFO] Channel 1, shared with 2 other access points seen
[ OK ] Router 192.168.1.1: no packet loss
```

| Exit code | Result | Check next |
|:---:|---|---|
| 0 | Healthy | |
| 1 | Not connected | Wi-Fi switch, password, distance |
| 2 | Weak signal | Move closer, or add an access point |
| 3 | Packets lost or no router | Busy channel, distance; some routers block ping |
| 64 | Usage or setup error | The message on screen |

The script needs NetworkManager. It reads the results of the last scan, so open
your Wi-Fi menu first if you want a fresh list of networks.

On 2.4 GHz, channels 1, 6 and 11 do not overlap. If many access points share
yours, try another of the three or use 5 GHz.
