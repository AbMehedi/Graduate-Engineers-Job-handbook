---
description: The language of security, risk as a number, design principles, and why every company should expect one employee to click.
---

# 33. Security Fundamentals

Security means protecting what matters against realistic attackers at an acceptable cost. It begins with clear vocabulary, a view of what you are defending, and design principles that make whole classes of attack impossible.
{ .lead }

Core for **every engineer**, assumed knowledge for **security** roles
{ .meta }

## 33.1 The CIA triad and its companions

| Property | Meaning | Broken by | Protected by |
|---|---|---|---|
| **Confidentiality** | Only authorised people can read | Data breach, eavesdropping | Encryption, access control |
| **Integrity** | Nothing is altered without permission | Tampering, injection, ransomware | Hashes, signatures, validation, audit logs |
| **Availability** | Systems work when needed | DDoS, ransomware, outages | Redundancy, rate limits, backups |
| Authenticity | You know who you are dealing with | Spoofing, phishing | Authentication, certificates |
| Non-repudiation | An action cannot be plausibly denied | Missing logs | Signatures, tamper-evident logs |

The properties can conflict. Locking an account after three wrong passwords protects confidentiality, and lets anyone lock out a user on purpose. Design is about choosing the balance for each asset.

## 33.2 Vocabulary

| Term | Definition | Example |
|---|---|---|
| Asset | Something of value | Customer database |
| Threat | A possible cause of harm | A criminal group that wants card data |
| Vulnerability | A weakness that can be used | SQL injection in the search page |
| Exploit | Code or a technique that uses it | A crafted search string |
| **Risk** | Likelihood × impact | High: public page and sensitive data |
| Attack surface | Every point an attacker can reach | APIs, login page, dependencies, employees |
| Attack vector | The path used | Phishing email with an attachment |
| Control | A safeguard that lowers risk | MFA, parameterised queries |
| Incident | An event that really causes harm | Confirmed theft of data |
| CVE, CVSS | Public ID of a vulnerability, severity from 0 to 10 | CVE-2021-44228 (Log4Shell), 10.0 |
| Zero-day | A flaw that is attacked before a patch exists | |

There are four ways to treat a risk: **mitigate** it with controls, **transfer** it with insurance or a contract, **avoid** it by not doing the risky thing, or **accept** it. Acceptance must be written down by someone with the authority to accept it.

### Putting a number on risk

The **annual loss expectancy** gives a common unit for comparing very different risks:

$$
\text{ALE} = \text{(events per year)} \times \text{(loss per event)}
$$

!!! example "Worked example: is this control worth buying?"

    A shop expects account-takeover fraud about 4 times a year, costing 150,000 taka each time. A control costs 200,000 taka per year and stops 80% of cases.

    $$
    \begin{aligned}
    \text{ALE before} &= 4 \times 150{,}000 = 600{,}000 \\
    \text{ALE after} &= 0.8 \times 150{,}000 = 120{,}000 \\
    \text{net benefit} &= 600{,}000 - 120{,}000 - 200{,}000 = 280{,}000 \text{ taka per year}
    \end{aligned}
    $$

    The inputs are estimates, so test them. If the control stopped only a third of cases, it would just break even.

ALE is weakest for rare disasters. A 1% chance of losing the company is not the same as losing 1% of it. For those, ask whether you could *survive* the event.

## 33.3 Design principles

| Principle | Meaning | Example |
|---|---|---|
| **Least privilege** | Minimum access, for the minimum time | The app's database user cannot drop tables |
| **Defence in depth** | Independent layers | Validation, parameterised SQL, limited user, monitoring |
| Secure by default | The starting state is "no" | New storage buckets are private |
| Fail securely | Errors do not open doors | Authorisation service down: refuse |
| **Zero trust** | Network location proves nothing | Verify every request, even internal ones |
| Separation of duties | Nobody completes a sensitive action alone | Authors cannot approve their own deployment |
| Small attack surface | Remove what you do not need | Closed ports, deleted endpoints |
| Simplicity | Simple designs can be checked | One reviewed auth library, not five |
| Complete mediation | Check on *every* access | Check the owner in every API call |
| Open design | Only keys are secret | Public, tested cryptography |
| Usability | People must be able to follow it | Passkeys, not a new password every 90 days |

One web request can pass through many layers:

<figure markdown="span">
![Eight layers in order: CDN and WAF, TLS, login with MFA, an access check for each object, input validation, SQL parameters, a limited database user, and logs, alerts and backups](../assets/figures/ch33-layers.svg)
<figcaption>If one layer fails, the next is still there.</figcaption>
</figure>

!!! example "Worked example: what do layers buy?"

    Suppose three layers each miss 10% of attacks. If their failures are **independent**, an attack passes all three with probability $0.1^3 = 0.001$, or 1 in 1,000.

    If all three depend on the same signature list, they fail together, and the probability stays near 0.1. Three copies of one idea are one layer. Choose controls that fail for *different* reasons.

## 33.4 Who attacks, and how

| Actor | Wants | Typical methods |
|---|---|---|
| Opportunists | Quick money | Mass phishing, stolen passwords, scans for known flaws |
| Organised crime | Large sums | Ransomware, fraud by business email |
| Insiders | Money, revenge, or just a mistake | Misuse of real access, accidental leaks |
| Hacktivists | Attention | DDoS, defaced pages, leaks |
| States | Information, disruption | Zero-days, supply chain, long hidden access |

Most breaches begin with something ordinary: stolen or weak credentials, phishing, a known flaw nobody patched, misconfigured storage, or an exposed secret. The basics prevent more incidents than exotic tools.

**MITRE ATT&CK** is a public catalogue of what attackers do after and before they get in: reconnaissance, initial access, execution, persistence, privilege escalation, credential access, lateral movement, exfiltration. Defenders use it to ask "at which of these stages would we notice?"

## 33.5 Security in the development process

| Phase | Activity |
|---|---|
| Design | Threat modelling ([Chapter 39](39-threat-modelling.md)), security requirements |
| Code | Secure coding rules, review, secret scanning before commit |
| Build | Static analysis (Semgrep, CodeQL), dependency scanning, SBOM |
| Test | Dynamic scanning (ZAP), fuzzing, penetration tests |
| Deploy | Signed artifacts, scanned infrastructure code, narrow credentials |
| Operate | Patches, logs, monitoring, incident response, bug reports |

```bash
pip install bandit pip-audit
bandit -r src/        # risky code patterns: eval, shell=True, weak hashes
pip-audit             # dependencies with known vulnerabilities
```

A flaw found in design costs a conversation. The same flaw found after release costs a migration, an apology and sometimes a fine.

## 33.6 Standards worth recognising

ISO/IEC 27001 (managing information security), the NIST Cybersecurity Framework (Govern, Identify, Protect, Detect, Respond, Recover), SOC 2 (controls at service providers), PCI DSS (card data), and data-protection laws such as GDPR. Engineers usually meet them as requirements: logs, access reviews, encryption, retention periods and duties to report breaches.

## 33.7 Real problem: somebody will click

**Situation.** A company with 200 employees suffers a phishing incident. Management proposes a yearly training course. The security lead has budget for *either* a large training programme *or* phishing-resistant login (passkeys) for everybody. Which?

**Model.** In a test campaign, 10% of employees clicked. After good training, suppose this falls to 3%. An attacker does not need everyone, only **one** person. With $n$ employees who each click with probability $p$, independently:

$$
P(\text{at least one click}) = 1 - (1 - p)^n
$$

**Analysis.**

<figure markdown="span">
![Chance that at least one employee clicks, against number of employees. At a 10 percent click rate it is near certain by 50 people. At 3 percent it reaches 78 percent at 50 people and 99.8 percent at 200. At 1 percent it reaches 87 percent at 200](../assets/figures/ch33-clicks.svg)
<figcaption>Training lowers each curve, but every curve ends at the top. A larger company cannot train its way to zero.</figcaption>
</figure>

```python
def at_least_one(p, n):
    return 1 - (1 - p) ** n

for p in (0.10, 0.03, 0.01):
    print(f"click rate {p:.0%}: one email each {at_least_one(p, 200):6.1%}, "
          f"after 5 campaigns {at_least_one(p, 200 * 5):.2%}")

# How low must the click rate be to give a 5% chance or less?
print(f"needed click rate: {1 - 0.95 ** (1 / 200):.3%}")
```

```text title="Output"
click rate 10%: one email each 100.0%, after 5 campaigns 100.00%
click rate 3%: one email each  99.8%, after 5 campaigns 100.00%
click rate 1%: one email each  86.6%, after 5 campaigns 100.00%
needed click rate: 0.026%
```

Cutting clicks from 10% to 3% is a real success, and it leaves the company just as exposed: from "certain" to 99.8%. A target of 5% would require 1 click in about 3,900 emails, which no group of busy people achieves.

So assume the click and ask what happens **next**:

```mermaid
flowchart LR
    A["click"] --> B{"password typed<br/>on a fake page"}
    B -->|"password only"| C["account taken"]
    B -->|"password and code"| D["code passed on in seconds,<br/>account taken"]
    B -->|"passkey"| E["wrong site address,<br/>nothing to steal"]
```

**Decision.** Buy the passkeys. They change the *consequence* of a click, which does not depend on 200 people being careful. Then add controls for the clicks that lead elsewhere: automatic updates, no administrator rights on laptops, separate accounts for administration, and an easy "report this email" button.

Keep a small amount of training, with a different goal. Prevention needs *everyone* to be right, but **detection needs only one** person to report. If each employee reports with probability 10%, the chance that at least one of 200 does so is practically 100%. Praise reports, and never punish clicks: people who fear blame stay silent.

**Where the model breaks.** Clicks are not independent. A convincing message fools many, a clumsy one fools none. A targeted email to one accountant is not covered by averages. Passkeys protect the login, not a user who is persuaded to transfer money, which needs a process: confirm new bank details through a second channel.

## Pitfalls

- **Treating security as a final check.** It is a property of the design.
- **Buying tools before fixing the basics:** patches, MFA, backups, least privilege.
- **Relying on secrecy of the design.** Assume the attacker has read your code.
- **Counting controls** and not asking whether they fail together.

## Interview questions

??? question "Explain the CIA triad with an example of each being broken."

    Confidentiality: a customer list is leaked. Integrity: an attacker changes a bank account number. Availability: ransomware or a flood of traffic stops the service.

??? question "What is the difference between threat, vulnerability and risk?"

    A threat could cause harm, a vulnerability is the weakness it would use, and risk combines the likelihood and the impact.

??? question "What is defence in depth?"

    Several independent layers, so that one failure is not fatal. For SQL injection: validation, parameterised queries, a limited database user and monitoring.

??? question "What does zero trust mean in practice?"

    Every request is authenticated and authorised, whatever network it comes from. Access is narrow and short-lived, and devices are checked too.

??? question "What causes most real breaches?"

    Stolen or weak credentials, phishing, unpatched known flaws, misconfiguration and exposed secrets.

??? question "Training cut phishing clicks from 10% to 3%. Is the company safe?"

    No. With 200 employees, the chance of at least one click is still 99.8%. Add controls that make a click harmless, such as passkeys.

!!! abstract "On the job"

    Every engineer is now expected to answer basic security questions. In security roles, this vocabulary is assumed from the first minute.
