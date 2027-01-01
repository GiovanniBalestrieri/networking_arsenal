# Level 2: Servers

**English** | [Italiano](README.it.md)

![A laptop reaches a frontend server, which passes API requests to a backend](../../assets/level-2.svg)

## Lecture

A server is a program that waits for requests on a port. The IP address selects
the machine and the port selects the program.

| Port | Service |
|---|---|
| 22 | SSH |
| 53 | DNS |
| 80 | HTTP |
| 443 | HTTPS |
| 3389 | Remote desktop (RDP) |

The **frontend** serves the pages you see. The **backend** runs the logic and
reads the data. Your laptop talks to the frontend, which passes requests such as
`/api/orders` to the backend. A program that does this, such as nginx, is called
a reverse proxy.

Error messages tell you how far a request got:

| You see | Meaning |
|---|---|
| `Connection refused` | The machine answered, but nothing listens on that port |
| `Connection timed out` | No answer: machine off, firewall or overload |
| `404` | The web server works, but that page does not exist |
| `502` | The frontend works, but got no valid answer from the backend |

## Try it

Start a small web server in an empty folder on the second machine:

```bash
mkdir -p ~/demo && cd ~/demo
echo "it works" > index.html
python3 -m http.server 8000
```

From the laptop:

```bash
curl -i http://192.168.1.30:8000/           # page and status code
curl -i http://192.168.1.30:8000/missing    # 404
nmap -p 22,80,8000 192.168.1.30             # open ports
```

Stop the server with Ctrl+C, run `curl` again and read the new error.

On a server you look after, these commands show what runs and why it failed:

```bash
ss -tln                         # listening ports
systemctl status nginx          # state of one service
journalctl -u nginx -n 30       # its last 30 log lines
```

## Exercises

1. The home page loads, but each request to `/api/` returns 502. Which machine
   do you check first?
2. `ss -tln` on the backend shows `127.0.0.1:8000`. The frontend runs on another
   machine and gets `Connection refused`. Why?
3. Should the router forward the backend's port to the internet?

<details>
<summary>Answers</summary>

1. The backend. The frontend answered you, so it works. Check the backend's
   service and its log.
2. `127.0.0.1` accepts connections from the same machine only. The backend has
   to listen on its network address.
3. No. Visitors need the frontend only. Keep the backend reachable from the
   frontend and block the rest.

</details>

## You pass when you can

- [ ] Explain the difference between refused, timed out, 404 and 502
- [ ] List the listening ports of a server
- [ ] Find the failed service in a frontend and backend pair

Next: [security level 2](../../security/level-2/README.md), then
[level 3](../level-3/README.md).
