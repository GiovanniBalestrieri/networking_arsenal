# Security level 2: Harden a server

**English** | [Italiano](README.it.md)

**Situation:** the frontend and backend from
[course level 2](../../courses/level-2/README.md). Someone keeps trying passwords
on the server.

## Test

Assess the server from your laptop:

```bash
nmap -sV 192.168.1.30       # open ports and software versions
```

For each port, ask who needs it, whether it encrypts traffic and whether the
version still gets security updates.

Then read the login attempts on the server:

```bash
sudo journalctl -u ssh --since today | grep "Failed password"
```

Count them per address:

```bash
sudo journalctl -u ssh --since today | grep "Failed password" |
  grep -oE 'from [0-9.]+' | sort | uniq -c | sort -rn | head
```

One address with many failures is a password-guessing attack. Check that it is
not a colleague or your own backup job before you block it.

## What to change

| Where | Review | Reason |
|---|---|---|
| SSH | Key login; then turn off password login | Nobody can guess a key |
| SSH | Root login and the list of allowed users | Fewer accounts to attack |
| SSH | Access from a VPN or known networks only | Hides the service from scanners |
| Firewall | Refuse incoming by default, then allow needed ports | The backend stays private |
| Fail2ban | Limits for failed logins and ban time | Slows down guessing |
| Fail2ban | The `recidive` jail | Bans repeat offenders for much longer |
| Nginx | HTTPS and its renewal | Protects logins and data in transit |
| Nginx | Version display and unused sites | Tells attackers less |

> [!WARNING]
> Keep one SSH session open while you change SSH or firewall settings, and test
> the login from a second terminal. Add your own address to the Fail2ban ignore
> list first.

## Exercises

1. An address returns an hour after each ban. Which Fail2ban feature helps?
2. `nmap` shows port 23 open. Why does that matter?

<details>
<summary>Answers</summary>

1. The `recidive` jail. It reads Fail2ban's own log and bans addresses that keep
   coming back.
2. Port 23 is Telnet, which sends passwords unencrypted. Replace it with SSH.

</details>

## You pass when you can

- [ ] Justify each open port on your server
- [ ] Find the address with the most failed logins
- [ ] Describe a safe order for changing SSH settings
