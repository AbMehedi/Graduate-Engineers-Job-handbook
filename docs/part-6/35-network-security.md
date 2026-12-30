---
description: Attacks by layer, firewalls, segmentation, VPNs and detection, with a hunt for a compromised machine in flow logs.
---

# 35. Network Security

Network security controls who may talk to whom, protects data on the way, and notices hostile traffic. The modern approach assumes the network is already hostile.
{ .lead }

Core for **DevOps**, **SRE** and **security** roles
{ .meta }

## 35.1 Attacks by layer

| Layer | Attack | What happens | Defences |
|---|---|---|---|
| 2 | ARP spoofing | A machine claims the gateway's address and intercepts the LAN | ARP inspection, encrypted protocols |
| 2 | MAC flooding, VLAN hopping | Traffic leaks to other ports or networks | Port security, no unused trunks |
| 3 | IP spoofing | False source address, used in reflection attacks | Filter at the edge (BCP 38) |
| 3 | BGP hijacking | Traffic is routed through the attacker | RPKI validation |
| 4 | SYN flood | The table of half-open connections fills up | SYN cookies, upstream scrubbing |
| 4 | Port scan | Finds open services | Expose less, detect scans |
| 7 | DNS spoofing | Users are sent to a false address | DNSSEC, encrypted DNS |
| 7 | HTTP flood, credential stuffing | Exhausted servers, stolen accounts | WAF, rate limits, MFA |
| Any | Interception | Traffic read or changed on the way | TLS with proper checks, HSTS, mTLS |

!!! example "Worked example: how cheap is a SYN flood?"

    A server keeps up to 1,024 half-open connections and drops each after about 60 seconds. To keep the table full, an attacker needs only

    $$
    \frac{1024}{60 \text{ s}} \approx 17 \text{ packets per second}
    $$

    At 60 bytes per packet that is 8 kbit/s, less than an old telephone modem. No amount of bandwidth on your side helps, because the scarce resource is *memory for state*.

    **SYN cookies** remove the state. The server encodes the connection details in its reply number and remembers nothing. Only a client that really received the reply can return the right number.

## 35.2 Firewalls

| Type | Decides by | Notes |
|---|---|---|
| Stateless filter | Each packet alone | Return traffic needs its own rule (cloud NACLs) |
| **Stateful** | The connection | Replies are allowed automatically (cloud security groups) |
| Next-generation | Application and user | Looks inside packets, often includes an IPS |
| WAF | HTTP content | Blocks common attacks and bots. Does not replace secure code |
| Host firewall | One machine | `ufw`, `nftables` |

Block incoming traffic by default and allow only what is needed. Restrict **outgoing** traffic too: malware must call home, and stolen data must leave.

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing                                 # tighten on sensitive hosts
sudo ufw allow 443/tcp
sudo ufw allow from 10.0.5.0/24 to any port 22 proto tcp        # before "enable"!
sudo ufw enable && sudo ufw status verbose
```

```text title="nftables equivalent"
table inet filter {
  chain input {
    type filter hook input priority 0; policy drop;
    ct state established,related accept
    iif lo accept
    meta l4proto { icmp, ipv6-icmp } accept     # IPv6 stops working without this
    tcp dport 443 accept
    ip saddr 10.0.5.0/24 tcp dport 22 accept
  }
}
```

## 35.3 Segmentation

In a flat network, one infected laptop can reach the database. **Segmentation** divides the network so that a break-in stays small:

```mermaid
flowchart TD
    I["Internet"] -->|443| E["Edge<br/>WAF, load balancer"]
    E -->|8080| A["App subnet<br/>private"]
    A -->|5432| D["Data subnet<br/>no internet route"]
    S["Admin through SSO<br/>and access proxy"] --> A
    L["Office laptops"] -. "no route" .-x D
```

!!! example "Worked example: counting paths"

    A company has 300 laptops, 40 application servers and 5 databases. In a flat network, each of the 345 machines can contact the 344 others: $345 \times 344 = 118{,}680$ possible paths.

    With segmentation, laptops reach only the proxy (300), the proxy reaches the servers (40), and the servers reach the databases ($40 \times 5 = 200$). That leaves 540 paths, 99.5% fewer to defend and to watch.

**Micro-segmentation** sets rules for each workload. In Kubernetes:

```yaml
# only the API pods may reach the database pods
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: db-allow-api-only}
spec:
  podSelector: {matchLabels: {app: postgres}}
  policyTypes: [Ingress]
  ingress:
    - from: [{podSelector: {matchLabels: {app: orders-api}}}]
      ports: [{protocol: TCP, port: 5432}]
```

!!! warning "A policy needs an enforcer"

    Kubernetes accepts a NetworkPolicy even when the network plugin ignores it. Test it: try to connect from a pod that should be refused.

**Zero trust** goes one step further. Being "inside" grants nothing. Every request is authenticated (user *and* device), authorised and encrypted.

## 35.4 Remote access

| Technology | Layer | Typical use |
|---|---|---|
| IPsec | 3 | Permanent links between offices and cloud |
| WireGuard | 3 | Fast, simple VPN |
| OpenVPN | 3 over TLS | Remote access |
| SSH bastion | 7 | Administration of private hosts |
| Identity-aware proxy (ZTNA) | 7 | Access to one application, by user and device |

A classic VPN puts a laptop "on the network", which is the very trust that zero trust removes. Prefer access to single applications, with SSO and MFA.

For SSH: no passwords, no root login, keys or short-lived certificates, a list of allowed groups and, ideally, no public port 22 at all.

## 35.5 Detection

| Tool | What it does | Examples |
|---|---|---|
| IDS | Watches and alerts | Suricata, Snort, Zeek |
| IPS | Sits in the path and blocks | Suricata in IPS mode |
| Flow logs | Who talked to whom, when, how much | VPC Flow Logs, NetFlow |
| SIEM | Collects and correlates logs | Splunk, Elastic, Sentinel, Wazuh |

**Signatures** find known attacks with few false alarms. **Anomaly detection** can find new ones, with many more false alarms. The base-rate calculation of [Chapter 3](../part-1/03-probability-statistics.md) decides whether anyone will still read the alerts after a month.

```text title="Suricata rule"
alert http any any -> $HOME_NET any (msg:"Possible SQLi UNION SELECT"; \
  http.uri; content:"union"; nocase; content:"select"; nocase; distance:0; \
  classtype:web-application-attack; sid:1000001; rev:1;)
```

## 35.6 DDoS

| Type | Exhausts | Example | Defence |
|---|---|---|---|
| Volumetric | Bandwidth | DNS or NTP amplification | Anycast CDN, scrubbing |
| Protocol | Connection state | SYN flood | SYN cookies, edge protection |
| Application | CPU, database | Requests to an expensive search page | WAF, rate limits, caching, scaling with a cap |

**Amplification** uses other people's servers. The attacker sends a small request with *your* address as the sender, and the large reply goes to you. If a 60-byte request causes a 3,000-byte reply, each 1 Gbit/s sent becomes 50 Gbit/s received. You cannot absorb that on your own line, so the filter must stand *before* it, at a provider.

## 35.7 See yourself as an attacker would

```bash
nmap -sV -Pn --top-ports 1000 staging.example.com      # open ports and versions
nmap --script ssl-enum-ciphers -p 443 staging.example.com
```

Only scan systems you own or have written permission to test. Scanning others can be illegal.

## 35.8 Real problem: a quiet machine that calls home

**Situation.** An office has 300 computers. Antivirus reports nothing. A partner company warns that data from your network has appeared for sale. The connections are encrypted, so you cannot read them. You have only flow logs: time, source, destination, bytes. Can you find the infected machine?

**Model.** Malware usually contacts its control server at regular intervals to ask for orders. This is called **beaconing**. People are irregular: bursts of clicks, then silence. So measure the *rhythm* of each pair of source and destination, not the content. For the gaps between connections, compute the **coefficient of variation**:

$$
\text{CV} = \frac{\text{standard deviation of gaps}}{\text{mean gap}}
$$

A perfect clock has CV = 0. Purely random arrivals have CV = 1 ([Chapter 3](../part-1/03-probability-statistics.md)). Human browsing, which comes in bursts, lies above 1.

**Analysis.** We simulate one working day. The malware adds 20% random variation to hide its rhythm:

```python
import numpy as np

rng = np.random.default_rng(7)
DAY = 8 * 3600
flows = {}                                                  # pair -> connection times

for pc in range(300):                                       # people: bursts and pauses
    for site in range(5):
        starts = rng.uniform(0, DAY, rng.integers(3, 12))
        clicks = [s + rng.exponential(8, rng.integers(3, 15)).cumsum() for s in starts]
        flows[f"pc{pc}", f"site{site}"] = np.sort(np.concatenate(clicks))

def every(seconds, jitter):
    return np.cumsum(seconds * rng.uniform(1 - jitter, 1 + jitter, int(DAY / seconds)))

for pc in range(300):                                       # harmless and regular
    flows[f"pc{pc}", "time-server"] = every(1024, 0.02)
flows["pc42", "cdn-update.example"] = every(300, 0.20)      # the malware

def cv(times):
    gaps = np.diff(times)
    return gaps.std() / gaps.mean()

regular = {pair: cv(t) for pair, t in flows.items() if len(t) >= 20 and cv(t) < 0.3}
machines = {}
for (pc, dest) in regular:
    machines.setdefault(dest, []).append(pc)
print(f"{len(flows):,} pairs, {len(regular)} are regular")
for dest, pcs in machines.items():
    print(f"  {dest}: {len(pcs)} machines, for example {pcs[0]}")
```

```text title="Output"
1,801 pairs, 301 are regular
  time-server: 300 machines, for example pc0
  cdn-update.example: 1 machines, for example pc42
```

<figure markdown="span">
![Connection times during one hour for three destinations. A person browsing appears as a few dense clusters. The time server and the malware both appear as evenly spaced marks](../assets/figures/ch35-beacon.svg)
<figcaption>One hour of connections. Encryption hides the content but not the rhythm.</figcaption>
</figure>

Regularity alone gives 301 results, nearly all of them the time server. The second question finds the culprit: **how many machines contact this destination?** Real services are contacted by everybody. An address that a *single* computer visits every five minutes all day has no innocent explanation in sight.

**Decision.**

1. **Do not switch the machine off.** Memory holds evidence. Isolate it from the network and take an image ([Chapter 39](39-threat-modelling.md)).
2. Search *all* logs for the same destination, the same IP address and the same domain registration. One infected machine is seldom alone.
3. Add up the bytes sent. That bounds how much could have been stolen.
4. **Block unknown destinations** for servers. A database server has no reason to contact the internet, and with that rule the malware would never have received an order.
5. Run this check every day, with a list of known regular services.

**Where the model breaks.** Patient attackers wait hours between calls, add far more variation, or hide in popular cloud services that every computer uses. The simulation here is much tidier than real traffic, where software updates, chat clients and monitoring all beacon. Expect dozens of harmless results on the first day and a much shorter list after a week of sorting. The method finds careless attackers, which is most of them.

## Pitfalls

- **A strong outer wall and nothing inside.**
- **Security groups open to `0.0.0.0/0` "for testing".**
- **No limits on outgoing traffic.**
- **Collecting logs that nobody reads.**

## Interview questions

??? question "What is the difference between a stateful and a stateless firewall?"

    A stateful one tracks connections and lets replies through automatically. A stateless one judges each packet alone, so replies need their own rule.

??? question "How does segmentation improve security?"

    It limits how far an attacker can move after the first break-in, and it reduces the number of paths to protect and monitor.

??? question "What is the difference between an IDS and an IPS?"

    An IDS watches and alerts. An IPS sits in the path and blocks, so a false alarm stops real traffic.

??? question "How would you protect a public API from DDoS?"

    A CDN or scrubbing service in front, a WAF, limits per client, caching, timeouts, and scaling with an upper limit so that the attack does not become a bill.

??? question "How does TLS prevent interception?"

    The certificate proves the server's identity, and the key exchange is signed, so nobody in the middle can take its place or read the data.

??? question "How should engineers reach production servers?"

    SSO and MFA through a bastion or access proxy, short-lived credentials, narrow permissions and recorded sessions. No shared keys.

??? question "Traffic is encrypted. What can you still detect?"

    Who talks to whom, when, how often and how much. Regular intervals, rare destinations and unusual volumes reveal beaconing and data theft.

!!! abstract "On the job"

    Security groups, network policies, access proxies and alert triage are daily work in DevOps and security operations.
