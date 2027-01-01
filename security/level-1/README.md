# Security level 1: Know what you expose

**English** | [Italiano](README.it.md)

**Situation:** the network from [course level 1](../../courses/level-1/README.md).
You want to know which doors your computer and router leave open.

## Test

On your computer:

```bash
ss -tln                     # programs that accept connections
sudo ufw status             # firewall state on Ubuntu
```

From a second machine, replace the address with your computer's:

```bash
nmap 192.168.1.10           # what others can see
```

`127.0.0.1` in the `ss` output means the program accepts local connections only.
`0.0.0.0` or `[::]` means it accepts connections from the network.

Check your Wi-Fi:

```bash
./diagnostics/wireless/wifi-check.sh
```

## What to change

| Where | Review | Reason |
|---|---|---|
| Computer | Services you do not use | A stopped service cannot be attacked |
| Computer | Firewall: refuse incoming by default | New programs stay private until you decide |
| Computer | Automatic security updates | Attackers look for known, unpatched faults |
| Router | Administrator password | Default passwords are public |
| Router | Wi-Fi security: WPA2 or WPA3 | Older modes can be broken |
| Router | Remote administration and WPS | Most homes need neither |
| Router | Guest network for visitors | Keeps their devices away from yours |

## You pass when you can

- [ ] Explain each listening port on your computer
- [ ] Show the difference between the local and the remote view
- [ ] Name who can log in to your router
