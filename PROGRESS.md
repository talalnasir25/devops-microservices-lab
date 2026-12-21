# PROGRESS — DevOps Lab Final (CSC418)

Live log of what was done, what went wrong and how it was fixed. Only real results are recorded here.

## Environment
| Item | Value |
|---|---|
| AWS region | **ap-southeast-2 (Sydney)** — see Problem P1 |
| EC2 | 1 × m7i-flex.large (2 vCPU, 8 GB RAM), Ubuntu 24.04, 40 GB gp3, id `i-0625f9966e317e830` |
| Elastic IP | 13.236.213.247 |
| Security group | `sg-04c5d2de37aa8782d` — 22/80/3000/9090 from owner IP only; 8080 from owner IP + GitHub webhook ranges (from `api.github.com/meta`) |
| Key pair | `devops-labfinal-key` (file kept in `~/.ssh`, outside the project folder) |
| Local tools | Git (already installed), AWS CLI 2.44.5 and GitHub CLI 2.108.0 (installed with winget) |
| GitHub user | talalnasir25 · DockerHub user: talalnasirjappa |

## Step log

### 2026-12-21 — Setup
1. Installed AWS CLI and GitHub CLI with `winget`. Logged in with `aws login` (browser) and `gh auth login --web` (scopes `repo, admin:repo_hook, workflow`). Both verified (`aws sts get-caller-identity`, `gh auth status`).
2. Checked EC2 permissions with a **dry-run** launch (creates nothing). us-east-1 denied, ap-southeast-2 succeeded (P1).
3. Created key pair, security group, instance and Elastic IP in ap-southeast-2 with the AWS CLI. Bootstrap script: `infra/user-data.sh` (swap, Docker, Jenkins, kubectl, Minikube, Helm, nginx).
4. Wrote 3 Flask microservices + frontend. Local unit-test run: **user-service 5 passed, product-service 4 passed, order-service 3 passed, frontend 3 passed (15 total)**.

## Problems and fixes
| # | Problem (real) | Cause | Fix | Impact |
|---|---|---|---|---|
| P1 | All EC2 calls in us-east-1 failed: `UnauthorizedOperation ... with an explicit deny in a service control policy` | us-east-1 is blocked by an AWS Organizations policy on the account | Dry-run in ap-southeast-2 returned "Request would have succeeded"; all resources created in ap-southeast-2 | None on the design; only the region changed |
| P2 | SSH to the new server timed out | The owner's internet connection changed public IP after the security group was created, so the "my IP only" rule no longer matched | Wrote `scripts/update-my-ip.ps1`, which moves only the owner rules (22/80/3000/9090/8080) to the current IP; GitHub rules untouched | Access stays restricted to one IP; script must be re-run if the IP changes again |
| P3 | Bootstrap stopped early; `cloud-init status: error`. Log: `NO_PUBKEY 7198F4B714ABFC68` / `The repository 'https://pkg.jenkins.io/debian-stable binary/ Release' is not signed` | `user-data.sh` used `jenkins.io-2023.key`, which expired in March 2026, so `apt-get update` failed and `set -e` stopped the script (only swap was created) | Changed to `https://pkg.jenkins.io/debian-stable/jenkins.io-2026.key` and re-ran the (idempotent) script on the **same** server over SSH — no second EC2 | ~10 min delay |
| P3b | First re-run with the 2026 key **still** failed with the same `NO_PUBKEY` error | The failed first run had left `/etc/apt/sources.list.d/jenkins.list`, so the re-run's *first* `apt-get update` (before the new key is downloaded) hit the old repo entry. Checked with `gpg --show-keys`: the file on disk was still the 2023 key, `[expired: 2026-03-26]` | Script now runs `rm -f /etc/apt/sources.list.d/jenkins.list` before the first `apt-get update`; re-ran on the same server | A few more minutes |
| P4 | Fault-tolerance test (kill 1 frontend pod + the only product-service pod): **70/72 requests OK (97.22%)**, 2 requests timed out (`HTTP 000`) at 14:19:59 and 14:20:03 | product-service ran a single replica, and pods were killed without a graceful drain, so in-flight calls from the frontend waited on a terminating pod | *Planned for the improvement phase*: 2 replicas minimum for product-service, `preStop` sleep so endpoints are removed before shutdown, shorter frontend → service timeouts. Re-measure afterwards | Short partial outage during a crash |

### 2026-12-21 — Stages 1–7 first run (before DockerHub token)
5. Created the public repo `talalnasir25/devops-microservices-lab` and pushed. Created the GitHub webhook (push events, JSON, **shared secret** piped from the server without printing). Ping delivery: `200 OK`.
6. Jenkins (apt, Java 21) configured by **Configuration as Code**: 1 executor, admin user, `github-webhook-secret` credential, pipeline job `microservices-pipeline`. 84 plugins, all active.
7. **Build #1 (started by the webhook push)**: Code Fetch ✅, Code Build ✅ (36 s, Docker agent `python:3.12-slim`), Unit Tests ✅ (7 s), Docker Images built all 4 images ✅ and then failed at push: `Could not find credentials entry with ID 'dockerhub-creds'`. Stages 5–8 skipped (expected; waiting for the token, see NEEDS_ME.md).
8. Manual run of the stage-5 commands with build #1 images: **Selenium 5 passed in 6.06 s** (home page, add user, add product, place order across all services, invalid input error).
9. Manual run of the stage-6 commands (images loaded with `minikube image load` because they are not on DockerHub yet): all 5 Deployments rolled out, PVC `Bound` to `postgres-pv`, HPA `cpu: 1%/50%` (metrics-server works), `/health` → `{"status":"ok","version":"v1"}`, nginx port 80 → 200.
10. Manual run of the stage-7 commands: Helm charts `prometheus-31.3.1` (Prometheus v3.17.0) and `grafana-10.5.15` (Grafana 12.3.1) deployed. Prometheus targets up: kubernetes-pods 5, kubernetes-service-endpoints 4. App metrics (req/s and p95 latency per service), pod CPU, replicas and HPA all return data. Grafana datasource health: "Successfully queried the Prometheus API"; dashboard provisioned.
    - Small fix: the HPA panel query returned 2 series (value and utilization); filtered to `metric_target_type="utilization"`.
11. **Persistence test**: inserted `persist-test-141949`, deleted pod `postgres-57476bf977-np94p`, new pod `postgres-57476bf977-dn46t` returned the same row ✅.
12. **Fault-tolerance test**: deleted one frontend pod and the product-service pod; replacements were Running within ~5 s; availability 70/72 (97.22%) → see P4.
