---
description: Hashing, encryption, signatures, password storage and TLS, with the reasons behind each rule and the cost of a stolen password table.
---

# 34. Cryptography

Cryptography provides confidentiality, integrity and authenticity from mathematics, but only if you use tested building blocks correctly. The first rule of applied cryptography is never to invent your own.
{ .lead }

Core for **backend** and **security** engineers
{ .meta }

## 34.1 The toolbox

| Goal | Tool | Use today | Avoid |
|---|---|---|---|
| Secrecy with a shared key | Authenticated encryption | AES-256-GCM, ChaCha20-Poly1305 | DES, RC4, AES-ECB, CBC without a MAC |
| Fingerprint | Hash | SHA-256, SHA-3, BLAKE2, BLAKE3 | MD5, SHA-1 |
| Integrity with a shared key | MAC | HMAC-SHA-256 | `sha256(key + message)` |
| Agreeing on a key | Diffie–Hellman | X25519, combined with ML-KEM | Static RSA key exchange |
| Proof of origin | Signature | Ed25519, ECDSA P-256, RSA-PSS with 3072 bits | RSA-1024 |
| Storing passwords | Slow, salted hash | Argon2id, scrypt, bcrypt | SHA-256, MD5 |
| Random values | Secure generator | `secrets`, `os.urandom` | `random` |

Three words that are often confused:

| | Reversible? | Key? | Purpose |
|---|---|---|---|
| **Encoding** (Base64) | By anyone | No | Move data safely through a text format |
| **Hashing** (SHA-256) | No | No | Fingerprint |
| **Encryption** (AES) | With the key | Yes | Secrecy |

## 34.2 Hash functions

A cryptographic hash turns any input into a short fixed-size digest.

```python
import hashlib

a = hashlib.sha256(b"hello").hexdigest()
b = hashlib.sha256(b"hellp").hexdigest()
print(a[:16], b[:16])
print("bits that differ:", bin(int(a, 16) ^ int(b, 16)).count("1"), "of 256")
```

```text title="Output"
2cf24dba5fb0a30e fdd7585e08c4e2af
bits that differ: 131 of 256
```

One changed letter flips about half the bits: the **avalanche effect**. A good hash is

- **Pre-image resistant.** Given $h$, you cannot find an $m$ with $H(m) = h$.
- **Second pre-image resistant.** Given $m_1$, you cannot find a different $m_2$ with the same hash.
- **Collision resistant.** You cannot find *any* two inputs with the same hash.

!!! example "Worked example: why 256 bits for 128-bit security?"

    By the birthday bound of [Chapter 3](../part-1/03-probability-statistics.md), a collision among $n$-bit hashes is expected after about $2^{n/2}$ attempts, not $2^n$.

    $$
    \begin{aligned}
    \text{MD5, 128 bits:}\quad & 2^{64} \approx 1.8 \times 10^{19} \text{ attempts at most} \\
    \text{SHA-256:}\quad & 2^{128} \approx 3.4 \times 10^{38} \text{ attempts}
    \end{aligned}
    $$

    At 22 billion hashes per second, $2^{64}$ takes about 27 years on one graphics card, or ten days on 1,000 of them. $2^{128}$ would take far longer than the age of the universe. (MD5 is much weaker still, because its design has flaws: collisions take seconds.)

## 34.3 Symmetric encryption

One secret key encrypts and decrypts. It is fast, because processors have AES instructions, and it protects the bulk of all data. Always use **authenticated** encryption (AEAD), which also detects tampering:

```python
import os
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

key = AESGCM.generate_key(bit_length=256)     # keep in a KMS, never in code
aes, nonce = AESGCM(key), os.urandom(12)      # a new nonce for every message
box = aes.encrypt(nonce, b"card ending 4242", b"order:501")
print(aes.decrypt(nonce, box, b"order:501"))

try:                                          # same bytes, moved to another order
    aes.decrypt(nonce, box, b"order:502")
except InvalidTag:
    print("rejected")
```

```text title="Output"
b'card ending 4242'
rejected
```

The third argument is **associated data**: not encrypted, but protected. Here it stops an attacker from copying encrypted card data from one order to another.

### Why a nonce must never repeat

AES-GCM turns the key and nonce into a stream of pseudorandom bytes $S$, and computes $c = m \oplus S$. If two messages use the same nonce, then

$$
c_1 \oplus c_2 = (m_1 \oplus S) \oplus (m_2 \oplus S) = m_1 \oplus m_2
$$

The key has cancelled. Whoever knows or guesses one message can read the other:

```python
xor = lambda a, b: bytes(x ^ y for x, y in zip(a, b))
c1 = aes.encrypt(nonce, b"PAY 00500 TAKA TO RAFI  ", None)
c2 = aes.encrypt(nonce, b"PAY 99000 TAKA TO AYESHA", None)     # same nonce: a mistake
print(xor(xor(c1, c2), b"PAY 00500 TAKA TO RAFI  "))           # no key needed
```

```text title="Output"
b'PAY 99000 TAKA TO AYESHA'
```

Repeating a nonce also lets an attacker forge messages. With random 96-bit nonces, change the key before about $2^{32}$ messages (4 billion). The risk of a repeat then stays below 1 in 4 billion.

### Why ECB is broken

ECB encrypts each 16-byte block separately, so equal blocks give equal output, and the structure of the data shows through:

```python
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

salaries = b"grade A: 050000 " * 2 + b"grade B: 090000 "
ecb = Cipher(algorithms.AES(key), modes.ECB()).encryptor().update(salaries)
blocks = [ecb[i:i + 16] for i in range(0, 48, 16)]
print([blocks.index(b) for b in blocks])       # which blocks are equal?
```

```text title="Output"
[0, 0, 2]
```

Without the key, anyone can see that the first two employees earn the same. In an image, the outline remains visible:

<figure markdown="span">
![Three grids of blocks. The original shows a letter A. After ECB encryption the colours differ but the letter A is still clearly visible. After GCM encryption the grid looks like random noise](../assets/figures/ch34-ecb.svg)
<figcaption>The same picture, encrypted block by block. ECB changes the colours and keeps the shape.</figcaption>
</figure>

## 34.4 Public-key cryptography

Each party has a **public** key to share and a **private** key to keep. This solves the problem of getting a shared key to someone you have never met. It is slow, so protocols use it only to agree on a symmetric key and to prove identity.

| Operation | Key used | Gives |
|---|---|---|
| Encrypt to someone | *Their* public key. They decrypt with their private key | Secrecy |
| Sign | *Your* private key. Anyone checks with your public key | Origin, integrity |
| Key exchange | Own private key and their public key | The same shared secret on both sides |

!!! example "Worked example: Diffie–Hellman with small numbers"

    Everyone knows the prime $p = 23$ and the base $g = 5$.

    **Step 1.** Alice picks a secret $a = 6$ and sends $A = 5^6 \bmod 23 = 8$.

    **Step 2.** Bob picks a secret $b = 15$ and sends $B = 5^{15} \bmod 23 = 19$.

    **Step 3.** Alice computes $B^a = 19^6 \bmod 23 = 2$. Bob computes $A^b = 8^{15} \bmod 23 = 2$.

    $$
    B^a = (g^b)^a = g^{ab} = (g^a)^b = A^b \pmod p
    $$

    Both have the secret 2, though only 8 and 19 were sent. An eavesdropper would have to recover $a$ from $g^a \bmod p$, the **discrete logarithm**. With 23 you can try every value. With a 256-bit elliptic curve nobody can.

```python
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey

print(pow(5, 6, 23), pow(5, 15, 23), pow(19, 6, 23), pow(8, 15, 23))

alice, bob = X25519PrivateKey.generate(), X25519PrivateKey.generate()
print(alice.exchange(bob.public_key()) == bob.exchange(alice.public_key()))

signer = Ed25519PrivateKey.generate()
signature = signer.sign(b"release v1.2")
signer.public_key().verify(signature, b"release v1.2")       # raises if altered
print("signature valid,", len(signature), "bytes")
```

```text title="Output"
8 19 2 2
True
signature valid, 64 bytes
```

!!! warning "Key exchange alone does not prove identity"

    Someone between Alice and Bob could run one exchange with each of them and read everything. That is why TLS also **signs** the exchange, with a key vouched for by a certificate.

**Quantum computers.** A large one could break RSA, Diffie–Hellman and elliptic curves. AES-256 and SHA-256 would remain strong. Traffic recorded today could be decrypted later, so NIST published replacements in 2024: **ML-KEM** for key exchange and **ML-DSA** for signatures. Major browsers already combine ML-KEM with X25519, so an attacker would have to break both.

## 34.5 Message authentication

A MAC proves that a message comes from someone who holds the shared key and has not been changed. Payment providers sign webhooks like this:

```python
import hmac, time

SECRET = b"webhook-signing-secret"

def sign(body: bytes, ts: int) -> str:
    return hmac.new(SECRET, f"{ts}.".encode() + body, hashlib.sha256).hexdigest()

def verify(body: bytes, ts: int, received: str, max_age=300) -> bool:
    fresh = abs(time.time() - ts) <= max_age                  # blocks old replays
    return fresh and hmac.compare_digest(sign(body, ts), received)

now, body = int(time.time()), b'{"event":"payment.succeeded","amount":4300}'
sig = sign(body, now)
print(verify(body, now, sig), verify(body.replace(b"4300", b"1"), now, sig),
      verify(body, now - 3600, sign(body, now - 3600)))
```

```text title="Output"
True False False
```

- **`compare_digest`** takes the same time wherever the first difference is. With `==`, an attacker could measure how many leading characters were right.
- **Verify the raw bytes**, before parsing the JSON. Parsing and writing it again may change the spacing.
- **Do not build `sha256(key + message)` yourself.** From that hash, an attacker can compute a valid hash for the message plus extra data without knowing the key (a **length-extension attack**). HMAC hashes twice to prevent it.

## 34.6 Password storage

Fast hashes are wrong for passwords, because the attacker benefits from the speed. Use a slow, memory-hard function with a **salt**, a random value for each user:

```python
def hash_password(pw: str) -> bytes:
    salt = os.urandom(16)
    return salt + hashlib.scrypt(pw.encode(), salt=salt, n=2**17, r=8, p=1,
                                 maxmem=2**28, dklen=32)

def check_password(pw: str, stored: bytes) -> bool:
    again = hashlib.scrypt(pw.encode(), salt=stored[:16], n=2**17, r=8, p=1,
                           maxmem=2**28, dklen=32)
    return hmac.compare_digest(again, stored[16:])

one, two = hash_password("tiger123"), hash_password("tiger123")
print("same password, same hash?", one == two)
print(check_password("tiger123", one), check_password("tiger124", one))
```

```text title="Output"
same password, same hash? False
True False
```

With these settings, each attempt needs $128 \times r \times n = 134$ MB of memory, which limits how many a graphics card can run at once. In production, prefer a maintained library such as `argon2-cffi`, which also stores the settings with the hash so you can raise them later.

The salt is not secret. It forces the attacker to attack each user separately. A **pepper** is an additional secret kept outside the database, so that a stolen table alone is not enough.

## 34.7 Certificates

How do you know that a public key really belongs to `shop.example.com`? A **certificate authority** checks control of the domain and signs a statement that links name and key.

```mermaid
flowchart LR
    A["Root CA<br/>built into your device"] -->|signs| B["Intermediate CA"] -->|signs| C["shop.example.com<br/>public key, dates"]
```

The client checks every signature in the chain, that the name matches, and that the dates are valid.

```bash
openssl s_client -connect example.com:443 -servername example.com </dev/null 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates
```

The longest allowed lifetime is shrinking: 200 days since March 2026, 100 days from March 2027 and 47 days from March 2029 ([CA/Browser Forum](https://cabforum.org/2025/04/11/ballot-sc081v3-introduce-schedule-of-reducing-validity-and-data-reuse-periods/)). Renewal by hand will not survive this. Automate it with ACME, for example through Let's Encrypt.

## 34.8 TLS 1.3

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    C->>S: hello, supported ciphers, key share
    S->>C: chosen cipher, key share
    Note over C,S: both compute the same secret
    S->>C: certificate, signature, finished (encrypted)
    Note over C: checks chain, name and signature
    C->>S: finished, first request
    C->>S: application data, encrypted both ways
```

TLS uses all the tools of this chapter: key exchange for the shared secret, a signature and certificate for identity, and AEAD for the data. It takes one round trip. The exchange keys are thrown away afterwards, which gives **forward secrecy**: stealing the server's private key later does not decrypt recorded traffic.

With **mutual TLS**, the client presents a certificate as well. It is common between internal services.

## 34.9 Key management

Most failures in cryptography are failures of key management. Keep keys in a KMS or hardware module, restrict and log their use, and plan rotation.

**Envelope encryption** makes rotation cheap. Each file or record gets its own data key. A master key, which never leaves the KMS, encrypts only the data keys. To rotate the master key you re-encrypt some small keys, not terabytes of data.

## 34.10 Real problem: the password table is stolen

**Situation.** An attacker copies the user table of a site with 1 million accounts. How long until the passwords are known? It depends on one decision made years earlier: which hash function was used.

**Model.** The attacker guesses passwords and hashes each guess. Three factors decide the time:

$$
\text{time} = \frac{\text{guesses per user} \times \text{number of users}^{\,*}}{\text{guesses per second}}
$$

\* Without salts, a single guess tests **all** users at once, so the number of users drops out.

**Analysis.** One consumer graphics card (an RTX 4090) reaches these speeds in a [published benchmark](https://gist.github.com/Chick3nman/32e662a5bb63bc4f51b847bb422222fd):

| Hash | Guesses per second | Compared with bcrypt |
|---|--:|--:|
| MD5 | 164,000,000,000 | 114 million × |
| SHA-256 | 22,000,000,000 | 15 million × |
| bcrypt, cost 12 | about 1,440 | 1 × |

(The benchmark gives 184,000 per second at bcrypt cost 5. Each step of the cost doubles the work, so cost 12 is $2^7 = 128$ times slower.)

```python
SHA256, BCRYPT12 = 22e9, 184_000 / 2 ** 7
USERS = 1_000_000

def pretty(s):
    for unit, size in (("years", 31_557_600), ("days", 86400), ("hours", 3600), ("min", 60)):
        if s >= size: return f"{s / size:,.1f} {unit}"
    return f"{s:.4f} s"

common = 10_000_000                                   # a list of leaked passwords
print("the 10 million most common passwords, against all users")
print("  SHA-256, no salt:", pretty(common / SHA256))
print("  SHA-256, salted: ", pretty(common * USERS / SHA256))
print("  bcrypt, salted:  ", pretty(common * USERS / BCRYPT12))

print("one user, every random password of 8 letters and digits")
print("  SHA-256:", pretty(62 ** 8 / SHA256), "  bcrypt:", pretty(62 ** 8 / BCRYPT12))
print("one user, a passphrase of 5 random words from 7,776")
print("  SHA-256:", pretty(7776 ** 5 / SHA256), "  bcrypt:", pretty(7776 ** 5 / BCRYPT12))
```

```text title="Output"
the 10 million most common passwords, against all users
  SHA-256, no salt: 0.0005 s
  SHA-256, salted:  7.6 min
  bcrypt, salted:   220.4 years
one user, every random password of 8 letters and digits
  SHA-256: 2.8 hours   bcrypt: 4,813.1 years
one user, a passphrase of 5 random words from 7,776
  SHA-256: 41.0 years   bcrypt: 626,714,061.7 years
```

Three lessons:

1. **Without a salt, everyone with a common password falls in a millisecond.**
2. **A salt multiplies the work by a million, and with a fast hash that is still only minutes.** The slow hash turns those minutes into centuries.
3. **Nothing protects "123456".** Against a single user, the first 1,000 guesses take less than a second even with bcrypt.

**Decision.** Use Argon2id, or bcrypt at cost 12 or more, tuned to about 100–300 ms on your own server. Refuse passwords from lists of known leaks. Do not demand special characters or regular changes. NIST [now forbids both](https://pages.nist.gov/800-63-4/sp800-63b.html) for systems that follow its rules. Offer passkeys, since there is then no password to steal.

How do you upgrade an *old* table when you do not know the passwords? Do not wait for logins. Wrap the existing hashes today:

$$
\text{stored} = \text{bcrypt}\big(\text{hex}(\text{SHA256}(\text{password}))\big)
$$

At each user's next login, replace the wrapped version with a direct modern hash.

**Where the model breaks.** Attackers rent many cards, so divide by 100 or 1,000 for a determined one. Real passwords are not random. People reuse them, so your users are in danger on *other* sites as well. That is why you must tell them quickly. And if attackers are still in your system, they can read passwords as users type them, which no hash prevents.

## Pitfalls

- **Inventing an algorithm or protocol.**
- **Encryption without authentication, ECB, or a repeated nonce.**
- **`random` for tokens.** Its output can be predicted. Use `secrets.token_urlsafe()`.
- **Treating Base64 as encryption.**
- **`verify=False` "just for now".** It removes the protection against interception completely.

## Interview questions

??? question "What is the difference between encryption, hashing and encoding?"

    Encryption is reversible with a key and gives secrecy. Hashing is one-way and gives a fingerprint. Encoding is reversible by anyone and only changes the format.

??? question "Why does TLS use both symmetric and asymmetric cryptography?"

    Asymmetric methods prove identity and agree on a key between strangers, but are slow. Symmetric encryption then protects the data quickly.

??? question "How should passwords be stored?"

    With Argon2id, scrypt or bcrypt, a unique salt for each user and a tuned cost. Never with a fast hash, and never encrypted.

??? question "What is a digital signature and what does it prove?"

    A value made with a private key that anyone can check with the public key. It proves origin and that nothing was changed.

??? question "What is forward secrecy?"

    Session keys come from temporary keys that are deleted. A later theft of the long-term key does not reveal earlier sessions.

??? question "What happens if you reuse a nonce in AES-GCM?"

    Combining the two ciphertexts cancels the key stream and reveals the XOR of the messages. The attacker can also forge messages.

??? question "Your old database has unsalted SHA-256 password hashes. How do you migrate?"

    Wrap all of them in bcrypt or Argon2 immediately, then replace each with a direct hash when the user next logs in.

!!! abstract "On the job"

    Webhook checks, password storage, TLS settings, secrets and token signing are ordinary backend work, not only the business of security teams.
