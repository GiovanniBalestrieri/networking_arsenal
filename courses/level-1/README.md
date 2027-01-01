# Level 1: Your first network

**English** | [Italiano](README.it.md)

![A laptop and a desktop connect through a switch to a router and the internet](../../assets/level-1.svg)

## Lecture

| Device | Job |
|---|---|
| Switch | Connects machines on the same network |
| Router | Passes traffic between your network and others |
| Gateway | The router address your machine sends outside traffic to |
| DNS server | Turns a name such as `example.com` into an IP address |

`192.168.1.10/24` means that the first 24 bits name the network. Machines from
`192.168.1.1` to `192.168.1.254` reach each other through the switch. For any
other address, your laptop sends the packet to the gateway.

Check a connection from the nearest point outwards. The first step that fails
tells you where to look.

| Step | Command | Healthy result |
|---|---|---|
| 1. Link | `ip -br link` | Your card shows `UP` |
| 2. Address | `ip -br addr` | An address such as `192.168.1.10/24` |
| 3. Gateway | `ip route` | A line with `default via` |
| 4. Router | `ping -c 3 192.168.1.1` | `0% packet loss` |
| 5. Internet | `ping -c 3 8.8.8.8` | `0% packet loss` |
| 6. Names | `dig +short example.com` | One or more addresses |

Then compare your findings with the arsenal:

```bash
./diagnostics/ethernet/nosudo-debug.sh
./diagnostics/wireless/wifi-check.sh
```

## Work on another machine

SSH opens an encrypted shell on a remote computer. The other machine needs the
`openssh-server` package.

```bash
ssh student@192.168.1.20        # connect to the desktop
mkdir -p projects/website       # create a folder inside another
cd projects/website             # enter it
echo "hello" > notes.txt        # write a file
cat notes.txt                   # read it
cp notes.txt backup.txt         # copy it
mv backup.txt old-notes.txt     # rename it
ls -l                           # list the folder
exit                            # return to your laptop
```

Remote desktop shows the other machine's screen. Windows and Ubuntu use RDP on
port 3389. Reach it from outside through a VPN or an SSH tunnel; do not open the
port to the internet.

## Exercises

1. Your laptop pings `8.8.8.8`, but no website opens by name. What do you check?
2. Your address is `192.168.0.52/24` and the router is `192.168.1.1`. Why does
   the ping fail?
3. Create `projects/network` on a second machine over SSH and save the output of
   `ip route` in it.

<details>
<summary>Answers</summary>

1. DNS. Run `dig example.com` and check which server answers.
2. The two addresses belong to different networks, so the laptop has no direct
   path to the router. It needs an address in `192.168.1.0/24`.
3. After connecting: `mkdir -p projects/network` and
   `ip route > projects/network/route.txt`.

</details>

## You pass when you can

- [ ] Draw your own network with its addresses
- [ ] Name the first failed step on a broken connection
- [ ] Create, move and read files on a remote machine

Next: [security level 1](../../security/level-1/README.md), then
[level 2](../level-2/README.md).
