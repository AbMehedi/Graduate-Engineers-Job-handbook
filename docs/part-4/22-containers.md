---
description: How containers really work, a production Dockerfile, Kubernetes basics, and a cluster that is full while its CPUs sit idle.
---

# 22. Virtualization and Containers

A virtual machine simulates hardware and runs its own kernel. A container is just a Linux process with a restricted view of the system. That is why containers start in a fraction of a second, and why their isolation is weaker.
{ .lead }

Core for **DevOps / SRE**, important for **backend** and **ML / AI** engineers
{ .meta }

## 22.1 Virtual machines and containers

| | Virtual machine | Container |
|---|---|---|
| Boundary | Virtual hardware, own kernel | Kernel namespaces and cgroups, shared kernel |
| Start time | Seconds to minutes | Milliseconds to seconds |
| Typical size | Gigabytes | Megabytes |
| Per host | Tens | Hundreds |
| Different OS kernel | Yes | No. Linux containers need a Linux kernel |
| Isolation | Strong by default | Depends on configuration. A kernel exploit can escape |
| Typical use | Multi-tenant clouds, legacy software | Services, CI, reproducible environments |

Docker Desktop on macOS and Windows runs a small Linux VM and puts the containers inside it.

**Hypervisors** are Type 1 when they run on the hardware or in the kernel (KVM, Xen, ESXi, Hyper-V) and Type 2 when they run as an application (VirtualBox). Hybrids give container-like speed with stronger isolation: Firecracker micro-VMs (used by AWS Lambda) and gVisor.

## 22.2 How containers work

Three kernel features do the work. **Namespaces** limit what a process can *see*:

| Namespace | Isolates | Effect |
|---|---|---|
| PID | Process IDs | Your application is PID 1 |
| Network | Interfaces, ports, routes | Its own IP address |
| Mount | Mount points | Its own root file system |
| UTS | Hostname | Its own hostname |
| IPC | Shared memory | No access to others' memory segments |
| User | User IDs | Root inside can be an ordinary user outside |
| Cgroup | Cgroup hierarchy | Sees only its own limits |

**Cgroups** limit what it can *use*. Too much memory leads to an OOM kill, exit code 137. Too much CPU leads to **throttling**: the process is paused, not killed.

**Overlay file systems** stack read-only image layers under one writable layer. Ten containers from one image share its layers on disk.

```bash
# The same primitives without Docker
sudo unshare --pid --fork --mount-proc --uts bash
hostname demo && ps aux        # you are PID 1, and almost alone
```

!!! example "Worked example: CPU throttling"

    A limit of 0.5 CPU means 50 ms of CPU time in every 100 ms period. A request needs 80 ms of CPU. It runs for 50 ms, waits for 50 ms, then runs its last 30 ms:

    $$
    50 + 50 + 30 = 130 \text{ ms}
    $$

    The request is 60% slower although the node may be idle. With four threads the 50 ms budget is used up in 12.5 ms and the container is then frozen for the rest of the period. This is why many teams set CPU *requests* but no CPU *limits*, and it explains slow requests in a container whose average CPU looks low.

## 22.3 Images and a production Dockerfile

```dockerfile title="Dockerfile"
# syntax=docker/dockerfile:1
FROM python:3.13-slim AS build
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.13-slim
WORKDIR /app
RUN useradd --create-home --uid 10001 appuser
COPY --from=build /install /usr/local
COPY . .
USER 10001
ENV PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
```

```text title=".dockerignore"
.git
.venv
.env
__pycache__
data/
```

| Practice | Why |
|---|---|
| Multi-stage build | Build tools stay out of the final image |
| Copy dependencies before code | Rebuilds reuse the cached layer |
| Slim base image, pinned version or digest | Fewer vulnerabilities, repeatable builds |
| Run as a non-root user | Limits the damage of a compromise |
| Exec-form `CMD ["…"]` | The application receives `SIGTERM` ([section 7.7](../part-2/07-operating-systems.md)) |
| No secrets in the image or in build arguments | Anyone with the image can read its layers, even deleted files |
| Log to standard output | The platform collects it |
| Scan images | Find vulnerable packages before release |

The files copied by `COPY . .` belong to root, so a compromised application cannot rewrite its own code.

!!! example "Worked example: what layer order is worth"

    Installing dependencies takes 90 s and copying code takes 2 s. Code changes in every build, dependencies in 1 build out of 50. With 40 builds a day:

    $$
    \begin{aligned}
    \text{code copied first:}\quad & 40 \times 92 \text{ s} \approx 61 \text{ min} \\
    \text{requirements first:}\quad & 40 \times (2 + 90/50) \text{ s} \approx 2.5 \text{ min}
    \end{aligned}
    $$

    A layer is rebuilt when its input changes **or any layer before it changed**. So put what changes least at the top.

```bash
docker build -t orders-api:1.0 .
docker run -d --name orders -p 127.0.0.1:8000:8000 --memory=512m orders-api:1.0
docker logs -f orders
docker exec -it orders sh
docker image history orders-api:1.0        # layers and their sizes
```

`-p 8000:8000` alone publishes the port on *every* network interface, and Docker's own firewall rules can bypass `ufw`. Bind to `127.0.0.1` for local work.

## 22.4 Storage and networking

- A container's file system is **temporary**. Use a **volume** for databases and uploads.
- Containers on the same user-defined network find each other by name.

```yaml title="compose.yaml"
services:
  api:
    build: .
    ports: ["127.0.0.1:8000:8000"]
    environment:
      DATABASE_URL: postgresql://app:app@db:5432/orders   # local development only
    depends_on:
      db: {condition: service_healthy}
  db:
    image: postgres:17
    environment: {POSTGRES_USER: app, POSTGRES_PASSWORD: app, POSTGRES_DB: orders}
    volumes: ["pgdata:/var/lib/postgresql/data"]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U app -d orders"]
      interval: 5s
volumes:
  pgdata:
```

## 22.5 Kubernetes

With many containers on many machines, something must place them, restart them, scale them and route traffic. Kubernetes does this **declaratively**. You describe the desired state, and controllers keep comparing it with reality and correcting the difference.

```mermaid
flowchart TD
    I["Ingress or Gateway: HTTP routing"] --> S["Service: stable address"]
    S --> P1["Pod"] & P2["Pod"] & P3["Pod"]
    D["Deployment: desired replicas, rolling updates"] --> R["ReplicaSet"]
    R -.->|creates| P1 & P2 & P3
```

| Component | Role |
|---|---|
| API server | The only entrance. Everything goes through it |
| etcd | Stores the cluster's state, using Raft |
| Scheduler | Chooses a node for each new pod |
| Controller manager | Runs the reconciliation loops |
| Kubelet | Agent on each node that runs the containers |

```yaml title="deployment.yaml"
apiVersion: apps/v1
kind: Deployment
metadata: {name: orders-api}
spec:
  replicas: 3
  selector: {matchLabels: {app: orders-api}}
  template:
    metadata: {labels: {app: orders-api}}
    spec:
      securityContext: {runAsNonRoot: true}
      containers:
        - name: api
          image: registry.example.com/orders-api:1.0.3
          ports: [{containerPort: 8000}]
          resources:
            requests: {cpu: 250m, memory: 256Mi}   # reserved when scheduling
            limits: {memory: 512Mi}                # going over: OOMKilled
          readinessProbe: {httpGet: {path: /healthz, port: 8000}}
          livenessProbe:
            httpGet: {path: /healthz, port: 8000}
            initialDelaySeconds: 10
          envFrom: [{secretRef: {name: orders-secrets}}]
---
apiVersion: v1
kind: Service
metadata: {name: orders-api}
spec:
  selector: {app: orders-api}
  ports: [{port: 80, targetPort: 8000}]
```

```bash
kubectl apply -f k8s/
kubectl get pods -o wide
kubectl describe pod <name>              # read the events at the bottom first
kubectl logs <pod> --previous            # output of the crashed container
kubectl rollout undo deployment/orders-api
```

| Status | Usual cause |
|---|---|
| `ImagePullBackOff` | Wrong image name, or missing registry credentials |
| `CrashLoopBackOff` | The application exits at start: bad config, missing variable, failed migration |
| `OOMKilled` | Memory limit exceeded |
| `Pending` | No node has enough *unreserved* CPU or memory |
| Running but not ready | Readiness probe failing |

**Readiness** decides whether a pod receives traffic. **Liveness** decides whether it is restarted. Keep liveness shallow. If it checks the database, one short database problem restarts every pod at once and turns a small incident into a large one.

By default, Kubernetes Secrets are only base64-encoded, not encrypted. Turn on encryption at rest or use an external secret manager.

## 22.6 Real problem: a full cluster that is 88% idle

**Situation.** A new service will not start: its pods are `Pending` with the message "insufficient cpu". The platform team is about to double the cluster. The dashboard shows average CPU use of 12%.

**Model.** The scheduler does not look at usage. It adds up **requests**, which are reservations. For each node:

$$
\text{pods per node} = \min\left(\left\lfloor \frac{C_{\text{node}}}{c_{\text{request}}} \right\rfloor,\; \left\lfloor \frac{M_{\text{node}}}{m_{\text{request}}} \right\rfloor\right)
$$

**Analysis.** There are 10 nodes, each with 4 usable CPUs and 16 GB. All services were created from one template that requests 1 CPU and 1 GB:

$$
\min(4/1,\; 16/1) = 4 \text{ pods per node}
\quad\Rightarrow\quad 40 \text{ pods, cluster full}
$$

Measured use per pod is 0.12 CPU on average and 0.30 at the 95th percentile, with 0.6 GB of memory.

<figure markdown="span">
![Per node of 4 CPUs: 4 reserved, 0.48 used on average and 1.2 at the 95th percentile. After right-sizing to 0.3, twelve pods fit in the same node](../assets/figures/ch22-requests.svg)
<figcaption>CPU on one node, before and after. The reserved part was mostly empty.</figcaption>
</figure>

Requests should reflect real need. Set CPU to about the 95th percentile (0.3) and memory above the observed peak (1 GB, because running out of memory kills the pod):

$$
\min(4/0.3,\; 16/1) = 13 \text{ pods per node}
$$

```python
import math

def cluster(nodes, cpu_request, mem_request, cpu=4, mem=16):
    per_node = min(math.floor(cpu / cpu_request), math.floor(mem / mem_request))
    return per_node, per_node * nodes

for label, request in (("template: 1 CPU ", 1.0), ("right-sized: 0.3", 0.3)):
    per_node, total = cluster(10, request, 1)
    print(f"{label}  {per_node:2d} per node, {total:3d} pods, "
          f"average CPU use {per_node * 0.12 / 4:.0%}")

need = math.ceil(40 / 12)                      # keep one slot per node spare
print(f"nodes needed for today's 40 pods: {need}, plus 1 spare = {need + 1}")
```

```text title="Output"
template: 1 CPU    4 per node,  40 pods, average CPU use 12%
right-sized: 0.3  13 per node, 130 pods, average CPU use 39%
nodes needed for today's 40 pods: 4, plus 1 spare = 5
```

**Decision.** Do not buy nodes. Lower the CPU requests, starting with the services that waste the most, a few at a time. The cluster can then *shrink* from 10 nodes to 5. At an assumed \$150 per node per month, that saves \$9,000 a year. The Vertical Pod Autoscaler can recommend values, and a policy should reject new services that copy the old template without thinking.

**Where the model breaks.** Averages hide peaks that happen together. If all services are busy at 10:00, a node with 13 pods needs $13 \times 0.3 = 3.9$ CPUs, which only just fits. Never apply the same reasoning to memory: too little CPU means *slow*, too little memory means *dead*. Also keep enough spare room for one node to fail, and spread the replicas of each service over several nodes.

## Pitfalls

- **The `latest` tag.** You cannot tell what is running, and you cannot roll back to it.
- **Data in the container's own file system.**
- **Kubernetes for one small service.** A managed container platform or a single VM is easier.
- **Mounting the Docker socket into a container.** That gives it root on the host.

## Interview questions

??? question "How does a container differ from a virtual machine?"

    A container is a process isolated by namespaces and cgroups on a shared kernel. A VM runs its own kernel on virtual hardware. Containers are faster and denser, VMs are better isolated.

??? question "What are namespaces and cgroups?"

    Namespaces limit what a process can see. Cgroups limit what it can use.

??? question "How do you make a Docker image smaller and safer?"

    Multi-stage build, slim or distroless base, `.dockerignore`, non-root user, pinned versions, no secrets, and scanning in CI.

??? question "A pod is in CrashLoopBackOff. How do you debug it?"

    `kubectl describe pod` for the events and exit code, `kubectl logs --previous` for the last output. Then check variables, secrets, config and recent changes. If needed, run the same image locally.

??? question "What is the difference between readiness and liveness probes?"

    A failed readiness probe removes the pod from traffic. A failed liveness probe restarts it.

??? question "Why can a pod be Pending when the cluster's CPU use is low?"

    The scheduler counts requests, not usage. If requests are too high, nodes are fully reserved while nearly idle. Taints, affinity rules or a volume in another zone are other causes.

!!! abstract "On the job"

    Nearly every company ships software in containers. Kubernetes is a core DevOps requirement and increasingly expected from backend and ML engineers.
