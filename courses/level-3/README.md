# Level 3: Larger networks

**English** | [Italiano](README.it.md)

![Two routers, each with a wired and a Wi-Fi network, joined by a backbone link](../../assets/level-3.svg)

## Lecture

Each router here has a wired network, a Wi-Fi network and a link to the other
router. That makes five private networks:

| Network | Location |
|---|---|
| `192.168.10.0/24` | Router A, wired |
| `192.168.11.0/24` | Router A, Wi-Fi |
| `192.168.20.0/24` | Router B, wired |
| `192.168.21.0/24` | Router B, Wi-Fi |
| `10.0.0.0/30` | Link between the routers |

A router picks the most specific route that matches the destination. Router A
needs a route that says "`192.168.20.0/24` is behind `10.0.0.2`". Without it,
router A uses its default route and sends the packet to the internet provider,
where it gets lost. Router B needs a route back, or replies never return.

Many home routers hide their machines behind one address (NAT). Two of them in a
row, called double NAT, let machines go out but block connections coming in. To
add Wi-Fi coverage without a second network, set the new device to access point
mode.

## Map an unknown network

Work in this order and draw as you go:

```bash
ip -br addr                            # your network
ip route                               # your gateway
./diagnostics/ethernet/nosudo-debug.sh # neighbours on your network
traceroute 192.168.20.30               # routers on the way
nmap -sn 192.168.20.0/24               # machines on another network
nmap 192.168.20.30                     # services on one machine
```

Each line of `traceroute` is one router. The last one that answers marks the
place to investigate. On site, add cables and ports with
[cable tracing](../../diagnostics/ethernet/README.md#tracing-a-cable).

## Compare Ethernet and Wi-Fi

| | Ethernet | Wi-Fi |
|---|---|---|
| Medium | One cable per machine | Shared air |
| Common fault | Bad cable or port | Weak signal, busy channel |
| First check | `cable-watch.sh` | `wifi-check.sh` |
| Use it for | Servers, desktops, access points | Laptops, phones |

## Exercises

1. A laptop on `192.168.11.0/24` opens the web server `192.168.20.30`. How many
   routers does the packet cross?
2. `traceroute 192.168.21.60` shows `192.168.11.1`, then your provider's router,
   then stars. What is wrong?
3. Laptops on router B's Wi-Fi reach the internet, but router A's machines cannot
   open connections to them. Name two possible causes.

<details>
<summary>Answers</summary>

1. Two: router A, then router B.
2. Router A has no route to `192.168.21.0/24`, so it uses the default route to
   the internet.
3. Router B uses NAT, or router A lacks the route. A firewall on router B or on
   the laptops can also block them.

</details>

## You pass when you can

- [ ] Draw a network you have not seen before, using terminal tools
- [ ] Find the router that loses a packet
- [ ] Choose between a router and an access point

Next: [security level 3](../../security/level-3/README.md).
