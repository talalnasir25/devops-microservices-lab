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

### 2026-12-21 — Load tests (Locust 2.48.0 on the EC2 host → frontend NodePort)
Workload: 75% `GET /api/products`, 25% `GET /`, wait 0.5–1.5 s per user. Raw data: `~/lab/results/<run>/` on the server (Locust CSV + HTML + replica/CPU samples every 10 s).

| Run | Users (+ramp) | Requests | Fail | Req/s | Avg ms | p50 | p95 | Max ms | Max product replicas | Max CPU frontend / product pod |
|---|---|---|---|---|---|---|---|---|---|---|
| A fixed, normal | 20 (+2/s) 3 min | 3478 | 0 | 19.3 | 8 | 6 | 14 | 48 | 1 | — |
| B HPA, normal | 20 (+2/s) 3 min | 3469 | 0 | 19.3 | 8 | 6 | 14 | 38 | 1 | — |
| A fixed, heavy | 100 (+1/s) 4 min | 18964 | 0 | 79.1 | 9 | 7 | 21 | 133 | 1 | 139m / 133m |
| B HPA, heavy | 100 (+1/s) 4 min | 18886 | 0 | 78.7 | 11 | 7 | 25 | 312 | 4 | 139m / 93m |
| C2 fixed, stress (clean re-run) | 250 (+2/s) 4 min | 40586 | 0 | 169.2 | 98 | 87 | 250 | 442 | 1 | 292m / 279m |
| D HPA, stress | 250 (+2/s) 4 min | 39771 | 0 | 165.8 | 119 | 75 | 330 | 1433 | 5 | 293m / 105m |

- HPA timeline, heavy (B): CPU 18% → 78% → 91% of the 50% target, replicas 1 → 2 (14:37:36) and up to 4.
- HPA timeline, stress (D): 1% → 47% → 195%, replicas 1 → 4 within 31 s (14:54:13 → 14:54:44), max 5.
- P5 (my mistake): the first fixed-stress run (C) overlapped Jenkins builds #5 and #6, started by my own git pushes, so I discarded it (it gave p95 390 ms) and re-ran it cleanly as C2. Rule since then: no pushes during experiments.
- **Bottleneck found (P6):** at 250 users both frontend pods sit at their 300m CPU limit (292m) while product-service pods under HPA use ~105m each. Scaling only product-service did **not** help: the HPA run's p95 (330 ms) was worse than one fixed replica (250 ms), because the throttled frontend is the real limit and new pods compete for the same 2 vCPU. Fix planned for the improvement phase: autoscale or raise the frontend's limit, then re-measure.

### 2026-12-21 — Access fix (P2 again)
- Talal could not open Jenkins in Chrome (`ERR_CONNECTION_TIMED_OUT`). His public IP had changed again. Ran `scripts/update-my-ip.ps1`; owner rules moved to the new /32. Checked from his PC: TCP 8080 open, `GET /login` → HTTP 200. The GitHub webhook ranges were unchanged; no rule wider than one IP for owner ports.

### 2026-12-21 — Full pipeline with DockerHub + failure demos
- DockerHub token added by Talal as Jenkins credential `dockerhub-creds` (UI). **Do not restart Jenkins**: JCasC lists only `github-webhook-secret`, so a restart could remove the UI credential.
- **Build #10** (manual, RUN_CLEANUP=false): all 7 stages SUCCESS, Cleanup skipped by its `when` condition. Images `talalnasirjappa/{user,product,order}-service:10`, `frontend:10` pushed and deployed. Durations: build 14 s, unit 6 s, images 50 s, Selenium 29 s, deploy 23 s, monitoring 5 s. Jenkins test count 20 (15 unit + 5 Selenium).
- Failure demos, chained so each next build proves the previous fix (all started by GitHub push):

| Build | Change pushed | Result |
|---|---|---|
| #11 | syntax error `def list_users(:` in user-service | **2. Code Build FAILED** — `SyntaxError: invalid syntax`; stages 3–8 skipped |
| #12 | syntax fixed + bug `total = price * quantity * 1.1` in order-service | Build ✅ (fix proven); **3. Unit Tests FAILED** — `assert 11.0 == 10.0` in `test_create_order_computes_total` (1 failed, 2 passed); stages 4–8 skipped |
| #13 | bug fixed + UI message changed "added" → "created" | Unit tests ✅ (fix proven), images ✅; **5. Selenium FAILED** — `test_add_user`: `assert 'User Ali-21a32c added' in 'User Ali-21a32c created'` (1 failed, 4 passed); failure screenshot `reports/screenshots/FAILED_test_add_user.png` archived; Deploy/Monitoring skipped |
| #14 | UI message restored | **All stages SUCCESS**, `:14` deployed |

- Jenkins HTML-report CSP: set at runtime (no restart) to allow inline styles/scripts in the sandbox so the pytest-html report shows its styling. A further change (adding `allow-same-origin` so the report's results table renders) was **blocked by the agent's safety check and not applied**; the report's summary line ("0 Failed, 5 Passed") plus the Jenkins JUnit page are used as proof instead.
- Pod-kill test repeated live for the screenshot (before the P4 fix): **72/73 requests OK (98.63%), 1 timed out**; replacement pods Running (37 s old) — consistent with the first run (70/72, 97.22%).
- P7: first rolling-update attempt (build #15, v2) was **not observed**: the capture window was started with `Start-Process -ArgumentList` and PowerShell 5.1 did not quote the multi-word command, so the checker never ran on the server (`/tmp/avail-rolling.log` did not exist). Fix: launch the capture as a normal background job; reset to v1 with build #16 and repeat v1 → v2 with the checker running (build #17).
- **Rolling update v1 → v2 (build #16 v1 → build #17 v2, started by GitHub push, checker running from 16:39:52)**: strategy `maxSurge: 1, maxUnavailable: 0`; first v2 answer 16:42:07; **293/295 requests HTTP 200 (99.32%)**; 2 timeouts (`HTTP 000`) while an old v1 pod was terminating (16:42:05) → same root cause as P4.

### 2026-12-21 — Fixes P4 and P6, re-tests
- **P4 fix (build #18)**: `preStop: sleep 5` + `terminationGracePeriodSeconds: 30` on all app Deployments, product-service HPA `minReplicas: 2`, frontend → service timeouts `(1 s connect, 3 s read)`.
  - Pod-kill re-test (same script): **75/75 OK (100%)**, repeated **75/75 (100%)**. Before: 70/72 (97.22%) and 72/73 (98.63%).
  - Rolling update during build #19 (old pods already had the drain hook): **644/644 OK (100%)**. Before the fix (v1 → v2, build #17): 293/295 (99.32%).
- **P6 fix (build #19)**: frontend HPA (2–4 replicas, 60% CPU), frontend CPU limit 300m → 500m, HTTP connection reuse (`requests.Session`) in frontend and order-service. Grafana HPA panels now show one line per HPA.
  - 250-user re-test **E** (both HPAs on, no pushes during the run, 17:02:43–17:06:43 UTC): 43,461 requests, **0 failures, 181.2 req/s, avg 24 ms, p50 9 ms, p95 84 ms, max 778 ms**. product-service HPA 2 → 5 replicas (CPU up to 123% of target), frontend HPA 2 → 4 (CPU up to 371% of target). Max pod CPU: frontend 214m (limit now 500m), product-service 131m.
  - Compared with before the fix: p95 **250 ms** (1 fixed replica) / **330 ms** (product HPA only) → **84 ms**; avg 98 / 119 → 24 ms; throughput 169.2 / 165.8 → 181.2 req/s.
- Screenshot notes: the first 06-05 capture fired before the 4-minute run had printed anything; the final 06-05 and 07-05 show the log and CSV **recorded during** run E, printed afterwards in a visible terminal (captions say so). Grafana 07-04 was captured live during run E.
- Build #20 (push of documentation/scripts, same app code as #19): all stages SUCCESS, `:20` deployed.

### 2026-12-21 — Final cleanup run (approved by Talal)
- **Build #21** (manual, RUN_CLEANUP = true, CLEANUP_DELAY_MINUTES = 5): all stages SUCCESS; `:21` deployed, then Cleanup took **5 min 24 s**: slept 300 s (17:26:56 → 17:31:56 UTC), then in 24 s uninstalled the Grafana and Prometheus Helm releases, deleted the `monitoring` namespace, both HPAs, all Deployments and Services, `postgres-pvc`, `postgres-pv`, the `microservices` namespace and `/data/postgres`, and removed the app containers and app images from the server's Docker.
- **P10**: the after-cleanup check showed `docker exec minikube docker images ...` failing with "Cannot connect to the Docker daemon": this Minikube uses **containerd**, so the pipeline's image cleanup inside Minikube did nothing (hidden by `set +e`); 40 cached `docker.io/talalnasirjappa/*` tags were left. Fix: Jenkinsfile now uses `crictl images` + `crictl rmi`; I ran the same corrected loop once by hand as the jenkins user → **0 app images left** (screenshot 08-04). The corrected step is committed but **not yet re-run end-to-end** (that needs another deploy + cleanup run). Third-party images (e.g. Grafana, kindnetd) remain in Minikube's cache.
- Kept on purpose: EC2 (running), Jenkins, Minikube, GitHub repo, DockerHub images (tags 10, 13–21, latest).
- Report fixes after Talal's review: Figure 1 redrawn (order → user/product, frontend → all three, all three → PostgreSQL, Locust outside Minikube, HPA 2–5 / 2–4); Section 8.2 "37 s" wording corrected (pod age, not recovery time; first run showed new pods Ready 5 s after creation); Section 8.1 no longer credits run E's improvement to scaling alone, notes one run per result; completion status, build numbers and Section 3.9 updated; layout tightened (blank space cropped from light screenshots, Grafana dashboards side by side); "I wrote it to be simple" → "It is kept simple". Final PDF: 38 pages, 44 figures, 0 pending.

### 2026-12-21 — End-to-end test of the P10 fix
- Pushed the final commit `af9263f`; the webhook started **build #22**, which I stopped after 1.3 s (ABORTED during checkout, nothing built or deployed).
- **Build #23** (manual, RUN_CLEANUP = true, CLEANUP_DELAY_MINUTES = 2): all stages SUCCESS; Cleanup 2 min 19 s (slept 120 s, 17:51:25 → 17:53:25 UTC, then 19 s of deletions). The corrected step ran `crictl rmi docker.io/talalnasirjappa/{frontend,order-service,product-service,user-service}:23` and printed `App images left inside Minikube: 0`.
- Independent check afterwards (`scripts/check_cleanup.sh`): 0 app images in Minikube, 0 on the server, 0 Helm releases, 0 PVs, `microservices` and `monitoring` namespaces not found, 0 busy Jenkins executors. **P10 fixed and verified.**
- DockerHub tags now: 10, 13–21, 23, latest. Jenkinsfile in the report is byte-identical to GitHub's.
