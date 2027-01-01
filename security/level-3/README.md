# Security level 3: Survive an overload

**English** | [Italiano](README.it.md)

![Requests from many clients fill a server; limits at the proxy keep it available](../../assets/overload.svg)

**Situation:** your website stops responding. The server is on and nothing was
changed. It may be a denial of service (DoS): more requests or connections than
the server can handle.

## Test

Use the demo server from [course level 2](../../courses/level-2/README.md) on a
machine you own, on your local network. `ab` comes with the `apache2-utils`
package. Start small:

```bash
ab -n 200 -c 10 http://192.168.1.30:8000/
```

Repeat with 20, then 40 simultaneous requests (`-c`), and note when answers slow
down. Stop if other people use the network. Cloud and hosting providers often
forbid load tests, so keep this at home.

During the test, watch the server:

```bash
ss -s                          # total connections
uptime                         # load
ss -Htn state established | awk '{print $4}' | sed 's/:[0-9]*$//' |
  sort | uniq -c | sort -rn | head
```

The last command lists the remote addresses. Many connections from one address
point to a single client; many addresses point to a distributed attack or to a
popular page.

## Respond

1. Confirm the cause: overload, a crashed service, a full disk or a broken link.
2. Save the logs and the time it started.
3. Limit or block the source if there are few addresses.
4. Call your provider if the line itself is full. Your server cannot fix that.
5. Write down what happened and what you changed.

## What to change

| Where | Review | Reason |
|---|---|---|
| Nginx | Requests and connections allowed per client | One client cannot use up the server |
| Nginx | Timeouts for slow clients | Frees connections held open on purpose |
| Nginx | Caching of pages that rarely change | Less work per visit |
| Firewall | New connections allowed per address | Stops simple floods early |
| Fail2ban | A rule that reads the proxy's limit log | Bans clients that keep hitting the limit |
| Network | Separate networks for servers, staff and guests | Trouble in one stays there |
| Provider | DDoS protection or a CDN | Absorbs more than your line can carry |
| Team | Monitoring and an alert | You find out before your users do |

Visitors from one office often share an address. Set limits with that in mind.

## You pass when you can

- [ ] Tell an overload from a crashed service
- [ ] Say at which load your demo server slows down
- [ ] Choose which limits belong to nginx, the firewall and the provider
