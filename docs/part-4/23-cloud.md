---
description: Cloud building blocks, networks, IAM and shared responsibility, and how to investigate a bill that doubled.
---

# 23. Cloud Computing

The cloud rents you computing, storage and networking through an API. The skill is not memorising service names. It is knowing the building blocks, how they fail, what they cost and who must secure what.
{ .lead }

Core for **DevOps / SRE**, important for **backend** and **ML / AI** engineers
{ .meta }

## 23.1 Service models

Who manages each layer?

| Layer | On-premises | IaaS | PaaS | SaaS |
|---|:-:|:-:|:-:|:-:|
| Data and access | you | you | you | **you** |
| Application | you | you | you | provider |
| Runtime | you | you | provider | provider |
| Operating system | you | you | provider | provider |
| Virtualisation, hardware | you | provider | provider | provider |
| Example | Own servers | EC2, Compute Engine | Cloud Run, App Engine, Heroku | Gmail, GitHub |

The first row never changes: **your data and who may see it are always your responsibility.**

| Deployment | Meaning |
|---|---|
| Public | Shared provider infrastructure (AWS, Azure, Google Cloud) |
| Private | Dedicated to one organisation (OpenStack, VMware) |
| Hybrid | Your own data centre connected to a public cloud |
| Multi-cloud | Several providers, for regulation, negotiation or resilience. It costs real engineering effort |

## 23.2 Regions and availability zones

A **region** is a location such as Singapore. It contains several **availability zones** (AZs): separate data centres with their own power, cooling and network, joined by fast links.

- **Several zones** survive the loss of a data centre. This is the standard for production.
- **Several regions** survive the loss of a region, at far higher cost and complexity.

Choose a region by distance to users, data-residency law, available services and price. For users in Bangladesh, Mumbai and Singapore are the usual candidates. Measure both.

## 23.3 Building blocks

| Need | AWS | Azure | Google Cloud |
|---|---|---|---|
| Virtual machines | EC2 | Virtual Machines | Compute Engine |
| Managed containers | ECS, EKS, Fargate | AKS, Container Apps | GKE, Cloud Run |
| Functions | Lambda | Functions | Cloud Run functions |
| Object storage | S3 | Blob Storage | Cloud Storage |
| Disks for VMs | EBS | Managed Disks | Persistent Disk |
| Shared files | EFS | Azure Files | Filestore |
| Relational database | RDS, Aurora | Azure SQL, Database for PostgreSQL | Cloud SQL, AlloyDB |
| NoSQL | DynamoDB | Cosmos DB | Firestore, Bigtable |
| Private network | VPC | VNet | VPC |
| Load balancer | ALB, NLB | Load Balancer, App Gateway | Cloud Load Balancing |
| DNS and CDN | Route 53, CloudFront | Azure DNS, Front Door | Cloud DNS, Cloud CDN |
| Queue, pub/sub, stream | SQS, SNS, Kinesis | Service Bus, Event Grid, Event Hubs | Pub/Sub |
| Identity | IAM | Entra ID and RBAC | Cloud IAM |
| Monitoring | CloudWatch | Azure Monitor | Cloud Monitoring |

| Storage | How it is accessed | Good for | Not for |
|---|---|---|---|
| Object | HTTP, whole objects by key | Uploads, backups, datasets, static sites | Databases, small edits in place |
| Block | A raw disk, normally for one VM | Operating systems, databases | Sharing between machines |
| File | Network file system | Files shared by several servers | The most demanding databases |

**Durability is not availability.** S3 is designed for eleven nines of *durability*: with 10 million objects you would expect to lose one every 10,000 years. Its *availability*, the chance that a request succeeds now, is far lower at about 99.99%. Neither protects you from deleting your own data. For that you need versioning and backups in another account.

## 23.4 A reference architecture

```mermaid
flowchart TD
    U["Users"] --> E["DNS, CDN and web firewall"]
    E --> LB["Load balancer"]
    subgraph vpc [Private network 10.0.0.0/16, two zones]
        subgraph pub [Public subnets]
            LB
            NAT["NAT gateway"]
        end
        subgraph app [Private application subnets]
            A1["App, zone a"] & A2["App, zone b"]
        end
        subgraph data [Private data subnets]
            DB[("Primary, zone a")] -->|synchronous copy| SB[("Standby, zone b")]
        end
    end
    LB --> A1 & A2
    A1 & A2 --> DB
    A1 & A2 -->|outbound only| NAT
```

**Security groups** are stateful firewalls attached to resources, and they can refer to each other:

| Resource | Accepts | From |
|---|---|---|
| Load balancer | 443 | The internet |
| Application | 8000 | The load balancer's security group |
| Database | 5432 | The application's security group |

Nothing in a private subnet has a public address.

## 23.5 Scaling

- **Vertical**: a bigger machine. Simple, but with a ceiling and usually a restart.
- **Horizontal**: more machines behind a load balancer. Needs stateless applications.
- **Auto-scaling**: adds and removes instances based on a metric, between a minimum and a maximum.
- **Serverless**: scales with requests, down to zero.

Auto-scaling is not instant. If a new instance needs 3 minutes to become ready and traffic grows by 10% per minute, load rises by $1.1^3 = 1.33$ before help arrives. So keep about a third of capacity spare, or scale on a schedule before a known peak.

!!! example "Worked example: functions or servers?"

    Assume a function with 512 MB that runs for 100 ms, at roughly \$0.20 per million calls plus \$0.0000167 per GB-second:

    $$
    \text{per million: } 0.20 + 10^6 \times 0.1 \text{ s} \times 0.5 \text{ GB} \times 0.0000167 \approx \$1.03
    $$

    Two small servers with a load balancer cost about \$60 a month, whatever the traffic. The two are equal at $60 / 1.03 \approx 58$ million calls per month, or about **22 requests per second** all day long.

    Below that, or with traffic in bursts, functions are cheaper. Above it, servers win. Engineering time often matters more than either.

## 23.6 Identity and shared responsibility

| The provider secures the cloud itself | You secure what you put in it |
|---|---|
| Buildings, hardware, hypervisor | Identities, roles and policies |
| Managed services and their patching | Network rules and public exposure |
| Global network | Encryption settings and key access |
| | Operating system patches on your VMs |
| | Your code, dependencies and data |

Most cloud data leaks come from the right-hand column: public storage, leaked keys and permissions that are too broad.

A **least-privilege** policy for an application that only reads invoices:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["s3:GetObject"],
    "Resource": "arn:aws:s3:::acme-uploads/invoices/*"
  }]
}
```

- Give workloads **roles** with temporary credentials, never long-lived keys in code.
- Require multi-factor login for people, above all for the root account.
- Turn on the audit log (CloudTrail or its equivalent) in every region.
- Block public access to storage unless the content is meant to be public.

```py
import boto3

s3 = boto3.client("s3")            # credentials come from the instance or pod role
url = s3.generate_presigned_url(
    "get_object",
    Params={"Bucket": "acme-uploads", "Key": "invoices/501.pdf"},
    ExpiresIn=300)                 # a link that works for five minutes
```

## 23.7 What drives cost

| Driver | What to know |
|---|---|
| Compute | On demand (full price), committed for 1–3 years (much cheaper), spot (cheapest, can be taken back at short notice) |
| Data transfer | Inbound is usually free. Outbound to the internet, between regions and between zones is billed |
| Always-on extras | NAT gateways, load balancers, public IPv4 addresses, idle disks |
| Managed services | More expensive than raw machines, often cheaper than your time |
| Storage class | Lifecycle rules move old objects to cheaper tiers. Reading them back costs extra |

On the first day: tag every resource with an owner and an environment, set a budget, and set a billing alert.

## 23.8 Cloud-native principles

The twelve-factor app, in short: configuration in the environment, stateless processes, databases and queues attached by address, logs written to standard output, fast start and clean shutdown, similar development and production environments, and strictly separate build, release and run stages.

## 23.9 Real problem: the bill that doubled

**Situation.** The monthly AWS bill went from \$4,000 to \$8,100. Traffic grew by 5%. Finance wants an explanation by tomorrow.

**Model.** A bill is a sum over line items, each price times quantity. Do not start with the largest item. Start with the largest **change**:

$$
\Delta_i = \text{this month}_i - \text{last month}_i
$$

**Analysis.** Group the cost explorer by usage type and compare:

| Item | Last month | This month | Change |
|---|---:|---:|---:|
| EC2 | \$2,200 | \$2,300 | +\$100 |
| RDS | \$900 | \$900 | 0 |
| **NAT gateway, data processed** | \$90 | \$2,790 | **+\$2,700** |
| **Logs, data ingested** | \$150 | \$1,250 | **+\$1,100** |
| Everything else | \$660 | \$860 | +\$200 |

Two items explain 93% of the increase. EC2 is still the largest line and is irrelevant here.

*NAT gateway.* At about \$0.045 per GB:

$$
\frac{\$2{,}700}{\$0.045/\text{GB}} = 60{,}000 \text{ GB per month} \approx 2 \text{ TB per day}
$$

What moves 2 TB a day out of a private network? A new image-processing job began on the 2nd and reads from **S3**. Its traffic leaves through the NAT gateway, although S3 is inside AWS. A *gateway endpoint* sends the same traffic directly [at no additional charge](https://aws.amazon.com/blogs/publicsector/part-1-best-practices-for-reducing-cross-az-and-nat-gateway-charges-in-amazon-vpc/).

*Logs.* At \$0.50 per GB, \$1,100 is 2,200 GB. A release on the 5th had left the log level at `DEBUG`.

```python
before = {"EC2": 2200, "RDS": 900, "NAT data": 90, "Logs": 150, "Other": 660}
after  = {"EC2": 2300, "RDS": 900, "NAT data": 2790, "Logs": 1250, "Other": 860}

change = {k: after[k] - before[k] for k in before}
total = sum(change.values())
running = 0
for item, d in sorted(change.items(), key=lambda x: -x[1])[:3]:
    running += d
    print(f"{item:9s} +${d:>5,}   {running / total:4.0%} of the increase so far")
print(f"NAT traffic: {change['NAT data'] / 0.045 / 30 / 1000:.1f} TB per day")
```

```text title="Output"
NAT data  +$2,700    66% of the increase so far
Logs      +$1,100    93% of the increase so far
Other     +$  200    98% of the increase so far
NAT traffic: 2.0 TB per day
```

**Decision.** Add the S3 gateway endpoint today: a few lines of Terraform and no change to the application. Set the log level back to `INFO` and keep logs for 30 days, not forever. Together that returns the bill to about \$4,300. To hear about it earlier next time, create a **daily** cost anomaly alert. This problem ran for four weeks, and a daily alert would have caught it at about \$140.

**Where the model breaks.** Prices differ by region and change over time, so check the current price list. A bill can also rise for a good reason. Divide by orders or active users, because **cost per customer** tells you whether you are wasting money or growing. And a sudden rise in compute in a region you never use is not a cost problem. It may be a stolen key mining cryptocurrency.

## Pitfalls

- **One availability zone** for something the business depends on.
- **Access keys in code, images or laptops.**
- **Clicking resources together in the console.** Nobody can review or repeat it ([Chapter 24](24-cicd-iac.md)).
- **Backups that nobody has ever restored.**

## Interview questions

??? question "What are IaaS, PaaS and SaaS? Give examples."

    IaaS rents machines (EC2). PaaS runs your code (Cloud Run, Heroku). SaaS is a finished product (Gmail). You manage less at each step and give up some control.

??? question "Explain the shared responsibility model."

    The provider secures the infrastructure. You secure identities, configuration, data, code and, on VMs, the operating system. The line moves with the service model, but data and access always stay with you.

??? question "Design a highly available web application in the cloud."

    CDN, load balancer over at least two zones, stateless auto-scaled application in private subnets, managed database with a standby in another zone, cache, queue for slow work, tested backups, monitoring.

??? question "What is the difference between object and block storage?"

    Object storage holds whole objects by key over HTTP and scales almost without limit. Block storage is a raw disk attached to a machine, with low latency and edits in place.

??? question "How does an application get access to S3 without stored keys?"

    Attach a role to the instance, task or pod. The SDK picks up temporary credentials automatically and renews them.

??? question "Your cloud bill doubled. Where do you look?"

    At the largest changes by usage type, not the largest items. Common causes are data transfer through NAT, log volume, idle or oversized resources, and compromised keys.

!!! abstract "On the job"

    Cloud certifications often filter candidates for DevOps roles, and these concepts cover much of the entry-level syllabus. Every design review also asks what a proposal will cost.
