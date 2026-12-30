---
description: Authentication, passkeys, sessions, JWT, OAuth and authorisation models, with the mathematics of guessing one-time codes.
---

# 38. Identity and Access Management

Every request raises two separate questions: who are you (authentication), and what may you do (authorisation)? Many serious breaches come from getting one of them wrong.
{ .lead }

Core for **backend** and **security** engineers
{ .meta }

## 38.1 Two questions

| | Authentication | Authorisation |
|---|---|---|
| Question | Who are you? | May you do this? |
| Means | Passwords, passkeys, certificates, SSO | Roles, policies, ownership |
| HTTP code | 401 | 403, or 404 to hide existence |
| Example | Login with a passkey | Only finance may issue a refund |

(The code 401 is called "Unauthorized", but means "not authenticated".)

## 38.2 Factors

| Factor | Examples | Weaknesses |
|---|---|---|
| Something you know | Password, PIN | Phishing, reuse, guessing |
| Something you have | Authenticator app, security key, phone | SMS codes: SIM swap, phishing. App codes: phishing |
| Something you are | Fingerprint, face | Not secret, cannot be changed. Usually only unlocks a local key |

**Passkeys** (WebAuthn) use a key pair. The site stores only the public key. The browser signs a challenge **together with the site's address**, so a signature made on a false site is worthless on the real one. This is what makes them resistant to phishing. Some passkeys stay on one device. Others are synchronised, encrypted, through the user's Apple, Google or password-manager account.

**Passwords**, following [NIST SP 800-63B](https://pages.nist.gov/800-63-4/sp800-63b.html) (revision 4, 2025):

- at least **15 characters** if the password is the only factor, at least 8 if there is a second one
- checked against lists of common and leaked passwords
- **no** rules about character types and **no** regular forced changes
- limited attempts, and slow hashes ([Chapter 34](34-cryptography.md))

### How authenticator apps work

Phone and server share a secret. Both compute an HMAC over the current 30-second interval and keep six digits:

```python
import base64, hashlib, hmac, struct, time

def totp(secret_b32, t=None, step=30, digits=6):
    counter = int(time.time() if t is None else t) // step
    mac = hmac.new(base64.b32decode(secret_b32), struct.pack(">Q", counter), "sha1").digest()
    offset = mac[-1] & 0x0F                                      # RFC 4226 truncation
    number = struct.unpack(">I", mac[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(number % 10 ** digits).zfill(digits)

secret = base64.b32encode(b"12345678901234567890").decode()     # test secret of RFC 6238
print(totp(secret, t=59, digits=8), "(the standard says 94287082)")
```

```text title="Output"
94287082 (the standard says 94287082)
```

The code proves possession of the secret, not the identity of the *site* asking for it. A false site can pass it on within seconds.

## 38.3 Sessions and tokens

| | Server-side session | Signed token (JWT) |
|---|---|---|
| The client holds | A random ID in a cookie | Signed claims |
| The server stores | Session data | Nothing |
| Ending it | Delete the session | Hard before it expires |
| Checking it | Look up in a shared store | Any service with the public key |
| Good for | Web applications | Between services, short-lived access |

For an ordinary web application, a server-side session in a cookie is simpler and safer.

A JWT has three parts, `header.payload.signature`. The payload is only **encoded**. Anyone can read it:

```python
import jwt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

private = Ed25519PrivateKey.generate()
ISSUER = "https://auth.example.com"

def issue(**extra):
    claims = {"sub": "user_42", "iss": ISSUER, "aud": "orders-api",
              "exp": int(time.time()) + 600, "scope": "orders:read"} | extra
    return jwt.encode(claims, private, algorithm="EdDSA")

def check(token):
    return jwt.decode(token, private.public_key(),
                      algorithms=["EdDSA"],               # never trust the header's choice
                      audience="orders-api", issuer=ISSUER,
                      options={"require": ["exp", "sub"]})

token = issue()
middle = token.split(".")[1]
print("readable by anyone:", base64.urlsafe_b64decode(middle + "==")[:32])
print("valid:", check(token)["scope"])
for name, bad in (("expired", issue(exp=int(time.time()) - 60)),
                  ("for another service", issue(aud="billing-api")),
                  ("altered", token[:-8] + "AAAAAAAA")):
    try: check(bad); print(name, "ACCEPTED")
    except jwt.InvalidTokenError as e: print(f"{name}: {type(e).__name__}")
```

```text title="Output"
readable by anyone: b'{"sub":"user_42","iss":"https://'
valid: orders:read
expired: ExpiredSignatureError
for another service: InvalidAudienceError
altered: InvalidSignatureError
```

Common mistakes: accepting whichever algorithm the header names (even `none`), not checking `exp`, `aud` and `iss`, tokens that live for days, and tokens in `localStorage`, where any injected script can read them.

## 38.4 OAuth 2.0 and OpenID Connect

**OAuth 2.0** lets an application use an API on your behalf without your password. **OpenID Connect** adds an *ID token* that says who you are. "Sign in with Google" is OpenID Connect.

The recommended flow is the **authorisation code flow with PKCE**:

```mermaid
%%{init: {'sequence': {'actorMargin': 20, 'width': 120, 'wrap': true}}}%%
sequenceDiagram
    actor U as User
    participant C as Client app
    participant A as Authorisation server
    participant R as API
    U->>C: click "Sign in"
    Note over C: create a random verifier,<br/>challenge = SHA256(verifier)
    C->>U: redirect with challenge and state
    U->>A: log in, MFA, consent
    A->>U: redirect back with code and state
    U->>C: code, state
    Note over C: check state
    C->>A: code and verifier
    Note over A: SHA256(verifier) = challenge?
    A->>C: access token, ID token, refresh token
    C->>R: request with access token
    Note over R: check signature, exp, aud, scope
```

The code travels through the browser and might be stolen on the way. **PKCE** makes it useless to a thief, who does not know the verifier. **State** ties the answer to the request, which prevents CSRF.

| Term | Meaning |
|---|---|
| Resource owner | The user |
| Client | The application that asks for access |
| Authorisation server | Issues tokens (Keycloak, Auth0, Okta, Entra ID) |
| Resource server | The API that accepts them |
| Scope | What the token allows, such as `orders:read` |
| Access token | Lives for minutes, used for APIs |
| Refresh token | Lives longer, gets new access tokens. Replace it at each use |
| Client credentials flow | A service authenticates as itself, without a user |

Do not use the implicit flow or the password grant in new systems. **SAML** is the older, XML-based standard for company single sign-on.

## 38.5 Authorisation models

| Model | Decides by | Example | Good for |
|---|---|---|---|
| ACL | A list per object | Ayesha may edit this file | Shared documents |
| **RBAC** | Role | `finance` may refund | Most business software |
| **ABAC** | Attributes and context | Doctors read records of their own department | Fine rules |
| ReBAC | Relationships | Members of the team that owns the folder | Collaboration products |

In practice they are combined. A role opens the door, and attributes decide about the particular object:

```python
from dataclasses import dataclass

ROLES = {"viewer": {"invoice:read"},
         "finance": {"invoice:read", "invoice:read_any", "invoice:refund"},
         "admin": {"invoice:read", "invoice:read_any", "user:manage"}}

@dataclass
class User: id: int; roles: set; department: str

@dataclass
class Invoice: owner_id: int; department: str; amount: int

def can(user, action, inv):
    allowed = set().union(*(ROLES.get(r, set()) for r in user.roles))
    if action not in allowed:
        return False                                              # role
    if action == "invoice:refund":                                # attributes
        return inv.department == user.department and inv.amount <= 100_000
    if action == "invoice:read":                                  # ownership
        return inv.owner_id == user.id or "invoice:read_any" in allowed
    return False                                                  # unknown: refuse

alice = User(1, {"finance"}, "retail")
print("refund, own department:  ", can(alice, "invoice:refund", Invoice(5, "retail", 40_000)))
print("refund, other department:", can(alice, "invoice:refund", Invoice(5, "wholesale", 40_000)))
print("refund, too large:       ", can(alice, "invoice:refund", Invoice(5, "retail", 400_000)))
print("viewer reads another's:  ",
      can(User(2, {"viewer"}, "retail"), "invoice:read", Invoice(5, "retail", 1)))
```

```text title="Output"
refund, own department:   True
refund, other department: False
refund, too large:        False
viewer reads another's:   False
```

The last line of `can` matters most. Anything not foreseen is refused. Keep such rules in one module or a policy engine (OPA, Cedar), not as `if user.is_admin` in a hundred places, and log each refusal.

## 38.6 Running IAM

- **SSO** with a central identity provider, and SCIM to create and remove accounts automatically.
- **Joiners, movers, leavers.** Access follows the job. People who change teams tend to *collect* rights, so remove the old ones.
- **Access reviews** at regular intervals. Delete rights nobody uses.
- **Privileged access** only when needed, with approval and an end time. Emergency accounts are locked away and raise an alarm when used.
- **Services** use short-lived credentials from their platform (cloud roles, Kubernetes service accounts, mTLS), never shared passwords.

## 38.7 Real problem: how safe is a six-digit code?

**Situation.** A payment app logs users in with a phone number and a six-digit SMS code. After 5 wrong attempts the code expires and the user must request a new one. The product team says: "One in a million, five tries. That is safe." Is it?

**Model.** One guess succeeds with probability $q = 10^{-6}$. After $k$ guesses:

$$
P(\text{success}) = 1 - (1 - q)^k \approx kq \quad \text{for small } kq
$$

So the only question is how large $k$ can become. The limit of 5 applies to each **code**, not to each **account**, and not to the **attacker**.

**Analysis.** *Attack 1: one account, patiently.* The attacker requests a new code every 10 minutes and tries 5 numbers each time. That makes $5 \times 144 = 720$ guesses per day.

*Attack 2: many accounts, once each.* The attacker does not care *whose* account opens. Phone numbers are easy to list.

```python
q = 1e-6
p = lambda k: 1 - (1 - q) ** k

print("one account, 720 guesses a day")
for days in (1, 30, 365):
    print(f"  after {days:3d} days: {p(720 * days):6.2%}")

print("5 guesses against each of 2,000,000 accounts")
print(f"  accounts opened: {2_000_000 * 5 * q:.0f} per round, "
      f"at least one: {p(10_000_000):.3%}")

print("with a limit of 10 wrong codes per account and day")
print(f"  one account after 365 days: {p(3650):.2%}")
```

```text title="Output"
one account, 720 guesses a day
  after   1 days:  0.07%
  after  30 days:  2.14%
  after 365 days: 23.11%
5 guesses against each of 2,000,000 accounts
  accounts opened: 10 per round, at least one: 99.995%
with a limit of 10 wrong codes per account and day
  one account after 365 days: 0.36%
```

<figure markdown="span">
![Chance of breaking into one chosen account over 365 days. With 720 guesses a day it climbs to 23 percent. With 10 guesses a day it stays below 0.4 percent](../assets/figures/ch38-otp.svg)
<figcaption>One chosen account. The length of the code is the same. Only the limit per account differs.</figcaption>
</figure>

Against a chosen victim, the attack succeeds in almost one year out of four. Against *everybody*, each round opens about ten accounts, and no single user sees more than five wrong attempts.

**Decision.**

1. **Count wrong codes per account and day**, across all codes. After 10, require another way to log in. That alone cuts the first attack to a 0.4% chance per year.
2. **Watch the global rate.** Normally, perhaps 3% of codes are mistyped. If 95% of attempts fail across the whole service, an attack is under way, although every account looks normal.
3. Limit requests per phone number, device and address. This also protects against criminals who generate SMS traffic for profit at your expense.
4. Longer codes help: 8 digits divide the risk by 100. A second factor, such as a device already known, helps much more.
5. For payments, offer **passkeys** or confirmation in the app. SMS codes can be phished or redirected by a SIM swap, which no guessing limit prevents.

**Where the model breaks.** It assumes evenly random codes. A generator built on `random` or the clock would be far weaker. Strict limits also have a cost: an attacker can lock out a user on purpose, so a lock should not affect devices that are already logged in. Real attackers combine methods, and the easiest is often to phone the user and ask for the code.

## Pitfalls

- **Different messages for "unknown user" and "wrong password"**, which reveal who has an account.
- **Password reset that is weaker than login.** It *is* a login.
- **Checking roles and forgetting ownership.**
- **Keeping the session ID after login.** Create a new one, or an attacker may already know it (session fixation).

## Interview questions

??? question "What is the difference between authentication and authorisation?"

    Who you are, and what you may do. Failures return 401 and 403.

??? question "Explain the OAuth 2.0 authorisation code flow with PKCE."

    The client sends the user to the authorisation server with a hashed secret. The user logs in, and a code comes back through the browser. The client exchanges the code and the original secret for tokens.

??? question "What is the difference between OAuth and OpenID Connect?"

    OAuth delegates access to an API. OpenID Connect adds a login layer with an ID token.

??? question "What must you check in a JWT?"

    The signature with a fixed algorithm, `exp`, `iss`, `aud`, and then the scopes for the action.

??? question "Compare RBAC and ABAC."

    RBAC grants by role and is simple to understand. ABAC decides by attributes and context and is more precise. They are often combined.

??? question "Why are passkeys resistant to phishing?"

    The browser includes the site's address in what is signed, so a signature from a false site is not valid elsewhere. There is no secret for the user to type.

??? question "A login uses 6-digit codes with 5 attempts each. What is missing?"

    A limit across codes for each account, and detection across accounts. Otherwise the attacker requests new codes for ever, or tries a few guesses on millions of accounts.

!!! abstract "On the job"

    Login, permissions, SSO and API tokens appear in nearly every product. Misconfigured IAM is one of the most frequent causes of cloud breaches.
