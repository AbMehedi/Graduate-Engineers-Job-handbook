---
description: Layers, subnetting, TCP, DNS, HTTP and troubleshooting, with a slow API call broken down into round trips.
---

# 10. Computer Networks

A network is a stack of layers. Each solves one problem and relies on the one below. If you can follow one HTTPS request through every layer, you can debug most connectivity problems.
{ .lead }

Core for **backend**, **DevOps / SRE** and **security** engineers
{ .meta }

## 10.1 The layers

| OSI layer | TCP/IP layer | Unit | Job | Examples | Device |
|---|---|---|---|---|---|
| 7 Application | Application | Message | What the program says | HTTP, DNS, SSH, gRPC | L7 load balancer |
| 6 Presentation | Application | | Encoding, encryption | TLS*, JSON, UTF-8 | |
| 5 Session | Application | | Managing a dialogue | TLS sessions* | |
| 4 Transport | Transport | Segment, datagram | Process to process, using ports | TCP, UDP, QUIC | L4 load balancer |
| 3 Network | Internet | Packet | Between networks | IPv4, IPv6, ICMP | Router |
| 2 Data link | Link | Frame | Across one local network | Ethernet, Wi-Fi | Switch |
| 1 Physical | Link | Bits | Signals | Copper, fibre, radio | Cable |

\* Real protocols do not fit the seven layers exactly. TLS sits between TCP and the application.

**Encapsulation**: each layer wraps the one above in its own header.

```text
[ Ethernet | IP | TCP | TLS [ HTTP request ] | checksum ]
  MAC        IP   ports
  addresses  addresses
```

!!! example "Worked example: how much of a packet is overhead?"

    An Ethernet frame carries up to 1,500 bytes. IPv4 and TCP headers take at least 20 bytes each, leaving 1,460 for data. On the wire each frame costs 38 more bytes for its header, checksum, preamble and gap.

    $$
    \text{full packet: } \frac{1460}{1538} \approx 95\%
    \qquad
    \text{1 byte of data: } \frac{1}{84} \approx 1.2\%
    $$

    (Frames have a minimum size, so the 1-byte case still takes 84 bytes on the wire.) Many tiny messages waste most of the link. That is one reason for batching.

## 10.2 IP addresses and subnets

An IPv4 address is 32 bits, written as four numbers from 0 to 255. In CIDR notation, `/n` means the first $n$ bits identify the network and the remaining $32 - n$ identify the host.

$$
\text{addresses} = 2^{32 - n}
\qquad
\text{usable hosts} = 2^{32 - n} - 2
$$

Two are reserved: the first names the network and the last is for broadcast.

!!! example "Worked example: 192.168.10.77/26"

    A /26 leaves 6 host bits, so blocks hold $2^6 = 64$ addresses and start at multiples of 64: 0, 64, 128, 192.

    In the last octet, 77 falls between 64 and 127. In binary, `77 = 01 001101`: the first 2 bits belong to the network and the last 6 to the host.

    | | Last octet | Address |
    |---|:-:|---|
    | Network: host bits all 0 | `01 000000` | 192.168.10.64 |
    | First host | `01 000001` | 192.168.10.65 |
    | Last host | `01 111110` | 192.168.10.126 |
    | Broadcast: host bits all 1 | `01 111111` | 192.168.10.127 |

    Usable hosts: $64 - 2 = 62$.

```python
import ipaddress

net = ipaddress.ip_network("192.168.10.77/26", strict=False)
print(net, net.netmask, net.broadcast_address, net.num_addresses - 2)

vpc = ipaddress.ip_network("10.0.0.0/16")
print([str(s) for s in vpc.subnets(new_prefix=18)])      # split into four
```

```text title="Output"
192.168.10.64/26 255.255.255.192 192.168.10.127 62
['10.0.0.0/18', '10.0.64.0/18', '10.0.128.0/18', '10.0.192.0/18']
```

Cloud providers reserve more than two addresses per subnet. AWS reserves five, so a /28 there gives 11 usable addresses, not 14.

| Range | Purpose |
|---|---|
| 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16 | Private networks (RFC 1918) |
| 127.0.0.0/8 | Loopback: this machine |
| 169.254.0.0/16 | Link-local. 169.254.169.254 is the cloud metadata service, a common attack target |
| 100.64.0.0/10 | Carrier-grade NAT |
| 0.0.0.0/0 | Every address: the default route |

**Routers** pick the most specific matching route, known as **longest-prefix match**. If a table holds `10.0.0.0/8` and `10.1.0.0/16`, a packet for 10.1.2.3 follows the /16. **NAT** lets many private addresses share one public address. **IPv6** has 128-bit addresses, which removes the shortage that made NAT necessary.

## 10.3 TCP and UDP

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    C->>S: SYN, seq = x
    S->>C: SYN-ACK, seq = y, ack = x+1
    C->>S: ACK, ack = y+1
    Note over C,S: Connected after one round trip
    C->>S: data
    S->>C: ACK
    C->>S: FIN
    S->>C: ACK, then FIN
    C->>S: ACK
    Note over C: The side that closed first waits in TIME_WAIT
```

TCP turns an unreliable network into an ordered stream of bytes:

- **Sequence numbers and acknowledgements.** Every byte is numbered. Missing data is sent again after a timeout or three duplicate ACKs.
- **Checksums** detect most corruption.
- **Flow control.** The receiver advertises how much it can accept, so a fast sender cannot flood it.
- **Congestion control.** The sender probes for capacity and backs off, so that the network itself does not collapse.

| | TCP | UDP |
|---|---|---|
| Connection | Handshake first | None |
| Delivery | Reliable and ordered | Best effort: may be lost, repeated or reordered |
| Header | 20 bytes or more | 8 bytes |
| Head-of-line blocking | Yes: one lost packet delays everything behind it | No |
| Used by | HTTP/1.1, HTTP/2, SSH, databases | DNS, calls, games, QUIC |

**QUIC** carries HTTP/3. It runs over UDP and rebuilds reliability separately for each stream, with TLS 1.3 built in. A lost packet delays only its own stream.

### Bandwidth is not speed

A sender may have only one window of unacknowledged data in flight, so throughput has a limit that has nothing to do with the link:

$$
\text{throughput} \le \frac{\text{window}}{\text{round-trip time}}
$$

!!! example "Worked example: a 1 Gbit/s link that delivers 2 Mbit/s"

    A transfer between continents has a 250 ms round trip and a 64 KB window:

    $$
    \frac{65{,}536 \times 8 \text{ bits}}{0.25 \text{ s}} \approx 2.1 \text{ Mbit/s}
    $$

    To fill 1 Gbit/s, the sender needs $10^9 \times 0.25 / 8 \approx 31$ MB in flight. This is the **bandwidth-delay product**. Modern systems grow the window automatically, but a loss shrinks it again. Long-distance copies therefore use several parallel connections or a nearby CDN.

## 10.4 Sockets

A socket is the programming interface to the network. The server binds a port, listens and accepts. The client connects.

```python
import socket, threading

def serve(listener):
    conn, _ = listener.accept()              # one established connection
    with conn:
        while data := conn.recv(1024):       # empty bytes = the client closed
            conn.sendall(data.upper())

listener = socket.create_server(("127.0.0.1", 0))    # port 0: any free port
threading.Thread(target=serve, args=(listener,), daemon=True).start()

with socket.create_connection(listener.getsockname()) as client:
    client.sendall(b"hello network")
    print(client.recv(1024))
listener.close()
```

```text title="Output"
b'HELLO NETWORK'
```

!!! warning "TCP has no message boundaries"

    One `sendall` may arrive as several `recv` results, and two may arrive joined. Real protocols mark boundaries with a length prefix or a delimiter, and the reader loops until a full message has arrived. The short example above works only because the message is tiny and local.

## 10.5 DNS

DNS turns names into addresses. No single server knows them all. Each level points to the next.

```mermaid
sequenceDiagram
    participant B as Browser and OS cache
    participant R as Resolver
    participant T as Root and .com servers
    participant A as Authoritative server
    B->>R: api.example.com?
    R->>T: who knows example.com?
    T->>R: ask this name server
    R->>A: api.example.com?
    A->>R: 203.0.113.10, TTL 300
    R->>B: 203.0.113.10
```

| Record | Maps | Example |
|---|---|---|
| A, AAAA | Name to IPv4, IPv6 | `api.example.com` → `203.0.113.10` |
| CNAME | Alias to another name | `www` → `example.com` |
| MX | Domain to mail server | `10 mail.example.com` |
| TXT | Free text | SPF, DKIM, domain verification |
| NS | Zone to its name servers | `ns1.provider.net` |
| PTR | Address to name | Mail server checks |

The **TTL** says how long an answer may be cached. Before a planned migration, lower it (for example from 86,400 to 300 seconds) at least one *old* TTL ahead of the change. Otherwise some users keep the old address for a full day.

## 10.6 HTTP

```http
GET /api/users/42 HTTP/1.1
Host: api.example.com
Accept: application/json

HTTP/1.1 200 OK
Content-Type: application/json
Cache-Control: max-age=60

{"id": 42, "name": "Rahim"}
```

| Version | Transport | Main change |
|---|---|---|
| HTTP/1.1 | TCP | Reuses connections. In practice one request at a time on each |
| HTTP/2 | TCP, with TLS in practice | Many streams on one connection, compressed headers |
| HTTP/3 | QUIC over UDP | No TCP head-of-line blocking, faster setup |

| Code | Meaning | Who should act |
|---|---|---|
| 2xx | Success | |
| 3xx | Look elsewhere, or use your cached copy | Client |
| 400, 401, 403, 404, 429 | Bad input, not authenticated, not allowed, not found, too many requests | Client |
| 500 | The server has a bug | Server |
| 502 | A proxy got an invalid answer from the server behind it | Server |
| 503 | Temporarily unavailable or overloaded | Server, client may retry later |
| 504 | A proxy waited too long for the server behind it | Server |

## 10.7 What happens when you open https://example.com

1. **URL.** The browser extracts scheme, host, port (443) and path, and checks whether the site must use HTTPS (HSTS).
2. **DNS.** Caches first, then the resolver. The result is an IP address.
3. **Routing.** The address is not local, so packets go to the default gateway. ARP finds the gateway's MAC address.
4. **TCP handshake** to port 443, or QUIC for HTTP/3.
5. **TLS handshake.** The server proves its identity with a certificate and both sides agree on session keys.
6. **HTTP request**, encrypted.
7. **Server side.** CDN or load balancer, then the application, then caches and databases.
8. **Response**: status, headers and body, usually compressed.
9. **Rendering.** HTML becomes the DOM and CSS the CSSOM. The browser fetches other files, runs JavaScript, lays out and paints.
10. **Reuse.** The connection stays open for later requests.

In an interview, give this in about 90 seconds. Then offer to go deeper into whichever step interests the interviewer.

## 10.8 Troubleshooting

| Question | Tool | What to look for |
|---|---|---|
| Does the name resolve? | `dig`, `dig +trace` | Wrong address, NXDOMAIN, stale TTL |
| Is the host reachable? | `ping`, `mtr` | Loss, or where latency jumps (many hosts block ping) |
| Is the port open? | `nc -zv host 443`, `ss -tlnp` | Refused or timeout |
| What does HTTP say? | `curl -v` | Status, redirects, TLS errors |
| What is on the wire? | `tcpdump`, Wireshark | Retransmissions, resets |

**Refused** means a machine answered but nothing listens on that port. **Timeout** usually means a firewall or security group silently dropped the packet. The first points to the application and the second to the network rules.

## 10.9 Real problem: a 20 ms API that takes over a second

**Situation.** Your API runs in the US. Logs show each request handled in 20 ms. Customers in Dhaka report more than a second per call. The backend team says "our side is fast", and they are right. Where does the time go?

**Model.** Light in fibre covers about 200,000 km per second. Dhaka to the US east coast is roughly 13,000 km in a straight line, so a round trip can never be below

$$
\frac{2 \times 13{,}000}{200{,}000} = 130 \text{ ms}
$$

Real routes are longer and pass through many devices, so assume a measured round-trip time (RTT) of 250 ms. Total time is then mostly a **count of round trips**.

**Analysis.** For a new connection with TLS 1.2:

| Step | Round trips | Time |
|---|:-:|:-:|
| DNS from a nearby resolver | | 20 ms |
| TCP handshake | 1 | 250 ms |
| TLS 1.2 handshake | 2 | 500 ms |
| Request and response | 1 | 250 ms |
| Server work | | 20 ms |
| **Total** | **4** | **1,040 ms** |

The server is responsible for 2% of the time. Making it twice as fast saves 10 ms. Removing round trips saves hundreds:

```python
def total(rtt, setup_trips, dns=20, server=20):
    return dns + (setup_trips + 1) * rtt + server

options = {
    "new connection, TLS 1.2": total(250, 3),
    "server made twice as fast": total(250, 3, server=10),
    "TLS 1.3": total(250, 2),
    "HTTP/3 (QUIC)": total(250, 1),
    "connection reused": total(250, 0, dns=0),
    "edge ends TLS nearby": 20 + 3 * 40 + 250 + 20,
    "edge serves from cache": 20 + 3 * 40,
}
for name, ms in options.items():
    print(f"{name:26s}{ms:5d} ms")
```

```text title="Output"
new connection, TLS 1.2    1040 ms
server made twice as fast  1030 ms
TLS 1.3                     790 ms
HTTP/3 (QUIC)               540 ms
connection reused           270 ms
edge ends TLS nearby        410 ms
edge serves from cache      140 ms
```

For the edge rows, the user's three round trips go to a server 40 ms away in Singapore or India, which keeps a warm connection to the US.

**Decision.** In order of effort:

1. Reuse connections in the client. Creating a new HTTP client per call is a common and invisible mistake.
2. Enable TLS 1.3 and HTTP/3.
3. Put a CDN in front, so that handshakes happen nearby and cacheable answers never cross the ocean.
4. If writes must be fast too, run a second region close to the customers. This brings in the replication problems of [Chapter 11](11-distributed-systems.md).

Also look for *chatty* APIs. Five calls in sequence cost five round trips even on a warm connection. One combined endpoint costs one.

**Where the model breaks.** It ignores packet loss and large responses, which need more round trips while TCP opens its window. Measure real users: `curl -w` reports the time at which each phase ended.

```bash
curl -so /dev/null https://example.com -w \
 'dns %{time_namelookup}  tcp %{time_connect}  tls %{time_appconnect}  first byte %{time_starttransfer}\n'
```

## Pitfalls

- **Testing only from next to the server.** Latency is invisible at 1 ms.
- **No timeout on network calls.** Many libraries wait forever by default.
- **Treating a timeout as "it did not happen".** The request may have succeeded.
- **Choosing overlapping address ranges** for networks that must later be connected.

## Interview questions

??? question "What happens when you type a URL into a browser?"

    See [section 10.7](#107-what-happens-when-you-open-httpsexamplecom).

??? question "Why is TCP reliable, and what does that cost?"

    Sequence numbers, acknowledgements, retransmission, flow control and congestion control. The costs are a handshake before any data, head-of-line blocking after a loss, and extra state and header bytes.

??? question "Why does DNS mainly use UDP?"

    A lookup is one small question and one small answer, so a handshake would double the time. DNS uses TCP for large answers and zone transfers, and may use TLS or HTTPS for privacy.

??? question "How many usable hosts are in a /27?"

    $2^{32-27} - 2 = 32 - 2 = 30$.

??? question "What is the difference between a 502 and a 504?"

    With 502 the proxy received an invalid response from the server behind it, for example because it crashed. With 504 it received no response in time.

??? question "Connection refused or connection timed out: what does each suggest?"

    Refused: the host replied with a reset because nothing listens on the port. Timed out: no reply at all, often because a firewall dropped the packets.

!!! abstract "On the job"

    VPC subnets, security groups, DNS records, load balancers, and debugging with `curl` and `dig` appear in every backend, cloud and security role.
