"""Report text. Every number here comes from PROGRESS.md / results.json (real runs)."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RES_PATH = os.path.join(HERE, "results.json")
RES = json.load(open(RES_PATH, encoding="utf-8")) if os.path.exists(RES_PATH) else {}

REPO = "https://github.com/talalnasir25/devops-microservices-lab"
HUB = "https://hub.docker.com/u/talalnasirjappa"


def results_blocks():
    """Experimental results tables, built from results.json (filled from real Locust runs)."""
    if not RES.get("load"):
        return [("note", "Load-test results will be added here after the experiments finish.")]
    rows = [["Run", "Users", "Requests", "Failures", "Req/s", "Avg (ms)", "p50 (ms)", "p95 (ms)", "Max replicas"]]
    for r in RES["load"]:
        rows.append([r["label"], r["users"], r["requests"], r["failures"], r["rps"], r["avg_ms"],
                     r["p50_ms"], r["p95_ms"], r["max_replicas"]])
    out = [("table", rows)]
    out += [("p", t) for t in RES.get("analysis", [])]
    return out


def problem_rows():
    return [["#", "Problem", "Cause", "Corrective action", "Impact"]] + RES.get("problems", [])


CONTENT = {
    "date": RES.get("date", "21 December 2026"),
    "sections": [
        # 1 ------------------------------------------------------------------
        {"title": "Application Description and Architecture", "blocks": [
            ("p", "The application is **Mini Shop**, a small online shop made of three Python Flask "
                  "microservices, a web frontend and a PostgreSQL database. It is kept simple, so "
                  "the focus stays on the DevOps pipeline, but the services really depend on each other: "
                  "placing an order needs the user service and the product service."),
            ("table", [
                ["Component", "Port", "What it does", "Talks to"],
                ["user-service", "5001", "Create, list and get users", "PostgreSQL"],
                ["product-service", "5002", "Create, list and get products (autoscaled by HPA)", "PostgreSQL"],
                ["order-service", "5003", "Places an order: checks the user and product, works out the total, saves it",
                 "user-service, product-service, PostgreSQL"],
                ["frontend", "5000", "HTML page with forms for users, products and orders", "all three services"],
                ["postgres", "5432", "Database, data kept on a PersistentVolume", "—"],
            ], [3, 1.3, 7.5, 4.5]),
            ("p", "Each service has a `/health` endpoint (used by Kubernetes probes) and a `/metrics` endpoint "
                  "for Prometheus. The metrics are `http_requests_total` (counter, labels: service, method, endpoint, "
                  "status) and `http_request_duration_seconds` (histogram). Gunicorn runs with **1 worker and 4 "
                  "threads** per pod, so each pod has one metrics registry and the counters are correct."),
            ("fig", "../report/architecture.png", "Architecture: GitHub → Jenkins → DockerHub → Minikube on AWS EC2, with Prometheus and Grafana"),
            ("p", "**Request flow:** browser → nginx on EC2 (port 80) → frontend NodePort 30080 → frontend pods → "
                  "ClusterIP Services of user/product/order services → PostgreSQL Service → PostgreSQL pod with PVC."),
        ]},
        # 2 ------------------------------------------------------------------
        {"title": "Cloud Infrastructure and Tools", "blocks": [
            ("p", "Everything runs on **one AWS EC2 instance**. I first tried us-east-1, but every EC2 call there was "
                  "denied by an AWS Organizations service control policy (`explicit deny in a service control policy`). "
                  "A dry-run launch in **ap-southeast-2 (Sydney)** succeeded, so all resources were created there."),
            ("table", [
                ["Resource", "Setting"],
                ["EC2 instance", "m7i-flex.large (2 vCPU, 8 GB RAM), Ubuntu 24.04 LTS, 40 GB gp3 disk, IMDSv2 required"],
                ["Elastic IP", "13.236.213.247 (fixed address for Jenkins and the GitHub webhook)"],
                ["Security group", "SSH 22, app 80, Grafana 3000 and Prometheus 9090: only my IP (/32). "
                                   "Jenkins 8080: my IP + GitHub webhook IP ranges from api.github.com/meta"],
                ["Key pair", "devops-labfinal-key (RSA). The .pem file is kept outside the project folder"],
                ["Swap", "4 GB swap file, swappiness 10 (the server only has 8 GB RAM)"],
            ], [4, 12.5]),
            ("table", [
                ["Tool", "Version / detail", "Used for"],
                ["Jenkins", "LTS from pkg.jenkins.io (Java 21), 1 executor, Configuration as Code", "CI/CD pipeline"],
                ["Docker CE + Compose plugin", "from download.docker.com", "Build agent, images, Selenium test stack"],
                ["Minikube", "docker driver, 2 CPU, 4.5 GB, Kubernetes v1.37.0, metrics-server addon", "Kubernetes cluster"],
                ["Helm", "v3", "Install Prometheus and Grafana"],
                ["Prometheus", "chart prometheus-31.3.1 (Prometheus v3.17.0)", "Metrics collection"],
                ["Grafana", "chart grafana-10.5.15 (Grafana 12.3.1)", "Dashboards"],
                ["Selenium", "selenium/standalone-chrome 4.35.0, Python selenium 4.35.0", "Functional tests"],
                ["pytest", "8.4.2 (+ pytest-html 4.1.1)", "Unit and functional test reports"],
                ["Locust", "2.48.0", "Load generation"],
                ["nginx", "Ubuntu package", "Forwards ports 80/3000/9090 to Minikube NodePorts"],
                ["GitHub / DockerHub", "talalnasir25 / talalnasirjappa", "Source code and image registry"],
            ], [3.5, 7.5, 5.5]),
            ("p", "Minikube's IP (192.168.49.2) is private to the server, so nginx on the host forwards public ports "
                  "to the NodePorts: 80 → 30080 (frontend), 3000 → 30300 (Grafana), 9090 → 30900 (Prometheus)."),
            ("fig", "00-01-aws-ec2-instance.png", "EC2 instance (m7i-flex.large, Ubuntu 24.04) running in ap-southeast-2"),
            ("fig", "00-02-aws-security-group.png", "Security group: owner IP only, plus GitHub webhook ranges on 8080"),
            ("fig", "00-03-server-tools.png", "Server: Ubuntu 24.04, 2 vCPU, 4 GB swap, Docker, Java 21, Jenkins, Minikube, kubectl, Helm, metrics-server"),
        ]},
        # 3 ------------------------------------------------------------------
        {"title": "Implementation Steps", "blocks": [
            ("h2", "3.1 Server setup"),
            ("ol", [
                "Installed AWS CLI and GitHub CLI on my PC with winget; signed in with `aws login` and `gh auth login --web`.",
                "Created the key pair, security group, instance and Elastic IP with the AWS CLI. The bootstrap script "
                "`infra/user-data.sh` adds swap and installs Docker, Jenkins, kubectl, Minikube, Helm and nginx, then starts "
                "Minikube with the metrics-server addon.",
                "Jenkins is configured by `jenkins/casc.yaml` (Configuration as Code): admin user, 1 executor, webhook secret "
                "credential and the pipeline job. Passwords and secrets are generated on the server and never stored in Git.",
                "Created the public GitHub repository and a webhook (push events, JSON, with a shared secret).",
            ]),
            ("h2", "3.2 Stage 1 — Code Fetch"),
            ("p", "Jenkins clones the repository on every push. The stage prints the repository URL, branch, commit, "
                  "author and `git status`."),
            ("fig", "01-01-github-repo.png", "Public GitHub repository with the source code"),
            ("fig", "01-02-github-webhook.png", "GitHub webhook recent deliveries: push events accepted by Jenkins (the one early ping failure is problem P3c)", 7.2),
            ("fig", "01-03-jenkins-started-by-push.png", "Build started automatically by the GitHub push"),
            ("fig", "01-04-jenkins-code-fetch-log.png", "Code Fetch stage: repository, branch and checkout status"),
            ("h2", "3.3 Stage 2 — Code Build"),
            ("p", "The build runs inside a `python:3.12-slim` Docker container (Docker as the build agent). For each "
                  "service it creates a virtual environment, installs `requirements.txt` and compiles the source."),
            ("fig", "02-01-jenkins-build-log.png", "Code Build stage installing dependencies in the Docker agent"),
            ("fig", "02-02-broken-build.png", "Failure demo 1 (build #11): a syntax error fails Code Build; all later stages are skipped"),
            ("h2", "3.4 Stage 3 — Unit Tests"),
            ("p", "pytest runs 15 unit tests (user 5, product 4, order 3, frontend 3) using SQLite and fake service "
                  "calls, so they need no database. Results are published with the JUnit plugin."),
            ("fig", "03-01-unit-test-results.png", "Test results published in Jenkins (20 = 15 unit + 5 Selenium tests)"),
            ("fig", "03-02-failing-unit-test.png", "Failure demo 2 (build #12): build passes (fix of demo 1), a unit test fails (assert 11.0 == 10.0), later stages skipped"),
            ("h2", "3.5 Stage 4 — Docker Images"),
            ("p", "Each image is tagged with the **Jenkins build number** (and `latest`) and pushed to DockerHub. "
                  "Stage 6 deploys exactly that build-number tag."),
            ("fig", "04-01-jenkins-docker-push.png", "Docker images built and pushed by Jenkins"),
            ("fig", "04-02-dockerhub-repos.png", "The four repositories on DockerHub"),
            ("fig", "04-03-dockerhub-tags.png", "Build-number tag 19 and latest (same digest) on DockerHub"),
            ("h2", "3.6 Stage 5 — Functional Tests (Selenium)"),
            ("p", "Before deployment, Jenkins starts a **temporary copy** of the whole app with Docker Compose "
                  "(`docker-compose.test.yml`: PostgreSQL, the 4 new images and a Selenium Chrome container). Five Selenium "
                  "tests cover the main workflow: page loads, add a user, add a product, place an order (uses all three "
                  "services) and an invalid-input error. pytest-html and JUnit reports are published, failed tests save a "
                  "browser screenshot, and the stack is removed afterwards."),
            ("fig", "05-01-selenium-report.png", "pytest-html Selenium report published in Jenkins: 5 passed, 0 failed (table body hidden by Jenkins' security sandbox, see P8)"),
            ("fig", "05-01b-selenium-junit.png", "The 5 Selenium tests in Jenkins' test results, all passed"),
            ("fig", "05-02-selenium-failed.png", "Failure demo 3 (build #13): unit tests pass (fix of demo 2, 8.3), a Selenium test fails, deployment is skipped"),
            ("fig", "05-03-selenium-failure-screenshot.png", "Browser screenshot saved automatically by the failed test: the page says \"created\" but the test expects \"added\""),
            ("fig", "00-05-stage-view-all-builds.png", "Stage view: demo failures #11–#13 stop at the failing stage; build #14 (all fixed) is green"),
            ("h2", "3.7 Stage 6 — Kubernetes Deployment"),
            ("p", "The manifests in `k8s/` are applied with the build-number tag. Each microservice has its own "
                  "Deployment and Service, PostgreSQL uses a PV and PVC, and product-service has an HPA (after the P6 fix the frontend has one too)."),
            ("fig", "06-00-jenkins-deploy-log.png", "Deploy stage log: every Deployment runs the image tag of the same build (#14)"),
            ("fig", "06-00b-jenkins-deploy-resources.png", "Deploy stage log: Services, HPA, PVC/PV and the smoke test"),
            ("fig", "06-01-k8s-resources.png", "Deployments, pods, Services and HPA in the microservices namespace"),
            ("fig", "06-02-k8s-pv-pvc.png", "PersistentVolume and PersistentVolumeClaim bound"),
            ("fig", "06-03-app-web-page.png", "The application running on Kubernetes"),
            ("fig", "06-04-persistence.png", "Persistence test: the row survives deleting the PostgreSQL pod (PV/PVC)", 8.4),
            ("fig", "06-05-hpa-scaling.png", "Both HPAs scaling during the 250-user Locust run (log recorded every 15 s during the run, printed afterwards)"),
            ("fig", "06-06a-pod-kill-before-fix.png", "Pod kill before the P4 fix: pods replaced automatically, 72/73 requests OK"),
            ("fig", "06-06b-pod-kill-after-fix.png", "Pod kill after the P4 fix: pods replaced automatically, 75/75 requests OK"),
            ("fig", "06-07-rolling-update.png", "Rolling update v1 → v2 by Jenkins (build #17) while the checker runs: 293/295 OK"),
            ("fig", "06-07b-rolling-update-after-fix.png", "Rolling update after the P4 fix (build #19): 644/644 OK (checker log printed after the run)"),
            ("fig", "06-08-app-v2.png", "Application showing version v2 after the rolling update"),
            ("h2", "3.8 Stage 7 — Prometheus and Grafana"),
            ("p", "Helm installs Prometheus (with kube-state-metrics and node-exporter) and Grafana. Grafana gets "
                  "Prometheus as its data source and the dashboard automatically from a ConfigMap."),
            ("fig", "07-01-prometheus-targets.png", "Prometheus targets: Kubernetes API server, nodes and cAdvisor"),
            ("fig", "07-01b-prometheus-app-targets.png", "Prometheus scraping the /metrics endpoint of every app pod (5/5 up)"),
            ("fig", "07-02-grafana-datasource.png", "Prometheus data source in Grafana: \"Successfully queried the Prometheus API\""),
            ("fig2", "07-03-grafana-dashboard.png", "Grafana dashboard (last 3 hours): CPU, memory, replicas, restarts, availability, latency, throughput", "07-04-grafana-under-load.png", "Same dashboard live during the 250-user test after the fixes (both HPAs scaled up, 0 restarts)"),
            ("fig", "07-05-locust-results.png", "Locust results of run E (250 users): 43,461 requests, 0 failures, p95 84 ms", 8.8),
            ("h2", "3.9 Stage 8 — Cleanup"),
            ("p", "Cleanup runs only when the `RUN_CLEANUP` parameter is ON. It first waits `CLEANUP_DELAY_MINUTES` so the app "
                  "and dashboards can be checked, then removes Prometheus/Grafana, the app's Deployments, Services, HPA, PVC and PV, "
                  "the app containers and the local app images. The EC2 instance, GitHub repo and DockerHub images are kept."),
            ("p", "**Result (build #21):** all stages passed. The Cleanup stage printed its message, slept exactly 5 minutes (17:26:56 → 17:31:56 UTC) and then removed everything in 24 seconds."),
            ("fig", "08-01-cleanup-parameter.png", "Build #21 parameters: RUN_CLEANUP on, CLEANUP_DELAY_MINUTES 5"),
            ("fig", "08-01b-cleanup-build-stages.png", "Build #21: all stages green, 8. Cleanup took 5 min 24 s (delay + deletions)"),
            ("fig", "08-02-cleanup-log.png", "Cleanup log: Helm releases, monitoring namespace, HPAs, Deployments, Services, PVC, PV and namespace deleted"),
            ("fig", "08-03-after-cleanup.png", "Check after build #21: no app namespaces, PV, Helm releases or server images; the Minikube image check failed (problem P10)"),
            ("p", "The check found one gap (P10): Minikube uses containerd, so the pipeline's `docker rmi` inside Minikube did nothing. I changed the step to `crictl rmi`, removed the leftovers once by hand (Figure below), then tested the corrected step end-to-end."),
            ("fig", "08-04-minikube-images-removed.png", "After running the corrected crictl command by hand: 0 app images inside Minikube"),
            ("p", "**End-to-end test of the fix (build #23, RUN_CLEANUP on, 2-minute delay):** every stage passed; Cleanup took 2 min 19 s (120 s delay + 19 s). This time the pipeline itself deleted the four `:23` images inside Minikube and reported 0 left."),
            ("fig", "08-05b-cleanup-build-stages.png", "Build #23: all stages green, 8. Cleanup 2 min 19 s"),
            ("fig", "08-05-corrected-cleanup-log.png", "Corrected Cleanup log (build #23): crictl rmi deletes the four :23 images in Minikube, \"App images left inside Minikube: 0\""),
            ("fig", "08-06-after-corrected-cleanup.png", "Independent check after build #23: 0 app images in Minikube and on the server, 0 Helm releases, 0 PVs, no app namespaces"),
            ("fig", "00-04-full-pipeline.png", "Complete pipeline run #14 started by GitHub push: all stages green, Cleanup skipped (RUN_CLEANUP off)"),
        ]},
        # 4 ------------------------------------------------------------------
        {"title": "Jenkins Pipeline Script and Stage Explanation", "blocks": [
            ("table", [
                ["Stage", "What it does", "What stops the pipeline"],
                ["1. Code Fetch", "checkout from GitHub; prints repo, branch, commit, git status", "clone error"],
                ["2. Code Build", "Docker agent python:3.12-slim; venv + pip install + compileall per service", "syntax / dependency error"],
                ["3. Unit Tests", "pytest per service, JUnit results published", "any failed test"],
                ["4. Docker Images", "docker build, tag = build number + latest, push to DockerHub", "build or push error"],
                ["5. Functional Tests", "Compose test stack + Selenium; HTML/JUnit reports; failure screenshots", "any failed Selenium test"],
                ["6. Deploy to Kubernetes", "kubectl apply with the same tag, rollout status, smoke test", "rollout timeout / smoke test"],
                ["7. Monitoring", "Helm upgrade --install Prometheus and Grafana, dashboard ConfigMap", "Helm error"],
                ["8. Cleanup", "only if RUN_CLEANUP: wait, then delete everything the pipeline created", "—"],
            ], [3.3, 9, 4.2]),
            ("p", "Other settings: `githubPush()` trigger, `disableConcurrentBuilds()`, a 90-minute timeout and timestamps. "
                  "The DockerHub token is a Jenkins credential (`dockerhub-creds`) used with `withCredentials` and "
                  "`docker login --password-stdin`, so it is never printed."),
            ("file", "Jenkinsfile", "Jenkinsfile"),
        ]},
        # 5 ------------------------------------------------------------------
        {"title": "Dockerfiles", "blocks": [
            ("p", "All four images use `python:3.12-slim`, install dependencies first (for layer caching), run as a "
                  "non-root user and start Gunicorn with 1 worker and 4 threads. Test files are excluded by `.dockerignore`."),
            ("file", "services/user-service/Dockerfile"),
            ("file", "services/product-service/Dockerfile"),
            ("file", "services/order-service/Dockerfile"),
            ("file", "frontend/Dockerfile"),
            ("file", "tests/selenium/Dockerfile", "File: tests/selenium/Dockerfile (Selenium test runner)"),
        ]},
        # 6 ------------------------------------------------------------------
        {"title": "Kubernetes YAML Files", "blocks": [
            ("p", "`DOCKERHUB_USER`, `IMAGE_TAG` and `APP_VERSION_VALUE` are replaced by the pipeline with `sed`. "
                  "The PostgreSQL password is a Kubernetes Secret created by the pipeline with a random value."),
            ("file", "k8s/10-postgres-storage.yaml", "PersistentVolume and PersistentVolumeClaim — k8s/10-postgres-storage.yaml"),
            ("file", "k8s/11-postgres.yaml", "PostgreSQL Deployment and Service — k8s/11-postgres.yaml"),
            ("file", "k8s/21-product-service.yaml", "product-service Deployment and Service — k8s/21-product-service.yaml"),
            ("file", "k8s/22-order-service.yaml", "order-service Deployment and Service — k8s/22-order-service.yaml"),
            ("file", "k8s/23-frontend.yaml", "frontend Deployment and NodePort Service — k8s/23-frontend.yaml"),
            ("file", "k8s/30-hpa.yaml", "Horizontal Pod Autoscaler — k8s/30-hpa.yaml"),
            ("file", "k8s/31-frontend-hpa.yaml", "Frontend Horizontal Pod Autoscaler (added by the P6 fix) — k8s/31-frontend-hpa.yaml"),
            ("note", "k8s/20-user-service.yaml has the same structure as order-service (port 5001); see the repository."),
        ]},
        # 7 ------------------------------------------------------------------
        {"title": "Prometheus Configuration and Grafana Dashboards", "blocks": [
            ("p", "Prometheus uses the chart's built-in Kubernetes scrape jobs: `kubernetes-nodes-cadvisor` (container CPU "
                  "and memory), `kubernetes-service-endpoints` (kube-state-metrics: replicas, restarts, readiness, HPA) and "
                  "`kubernetes-pods`, which scrapes every pod with the annotation `prometheus.io/scrape: \"true\"`, i.e. our "
                  "Flask `/metrics` endpoints."),
            ("file", "monitoring/prometheus-values.yaml"),
            ("file", "monitoring/grafana-values.yaml"),
            ("table", [
                ["Dashboard panel", "PromQL (namespace=\"microservices\")"],
                ["Pod CPU", "sum by (pod) (rate(container_cpu_usage_seconds_total[1m]))"],
                ["Pod memory", "sum by (pod) (container_memory_working_set_bytes)"],
                ["Replicas", "kube_deployment_status_replicas_available, HPA current/desired replicas"],
                ["Restarts", "kube_pod_container_status_restarts_total"],
                ["Pod availability", "available / spec replicas per deployment; ready pods"],
                ["Throughput", "sum by (service) (rate(http_requests_total[1m]))"],
                ["Response time", "histogram_quantile(0.95, ... http_request_duration_seconds_bucket) and average"],
                ["Errors", "rate of http_requests_total with status 5xx"],
            ], [4, 12.5]),
            
        ]},
        # 8 ------------------------------------------------------------------
        {"title": "Experimental Results", "blocks": [
            ("h2", "8.1 Workload and scaling (Locust)"),
            ("p", "Locust (2.48.0) ran on the EC2 host against the frontend NodePort. Each user waits 0.5–1.5 s between "
                  "requests; 75% of requests are `GET /api/products` (frontend → product-service → PostgreSQL) and 25% are "
                  "`GET /` (calls all three services). Normal load = 20 users (+2/s). Heavy load = 100 users added gradually "
                  "(+1 user per second). Each was run with product-service **fixed at 1 replica** (HPA removed) and with the "
                  "**HPA on** (1–5 replicas, target 50% CPU of a 100m request)."),
        ] + results_blocks() + [
            ("h2", "8.2 Fault recovery"),
        ] + [("p", t) for t in RES.get("fault", ["Results will be added after the test."])] + [
            ("h2", "8.3 Rolling update"),
        ] + [("p", t) for t in RES.get("rolling", ["Results will be added after the v1 → v2 update."])] + [
            ("h2", "8.4 Data persistence"),
        ] + [("p", t) for t in RES.get("persistence", ["Results will be added after the test."])]},
        # 9 ------------------------------------------------------------------
        {"title": "Problems, Corrective Actions and Impact", "blocks": [
            ("p", "These are the real problems I hit during the project, taken from my progress log."),
            ("table", problem_rows(), [0.8, 4, 4, 4.7, 3]),
        ] + [("p", t) for t in RES.get("bottleneck", [])]},
        # 10 -----------------------------------------------------------------
        {"title": "GitHub Repository and DockerHub Images", "blocks": [
            ("table", [
                ["Item", "Link / reference"],
                ["GitHub repository", REPO],
                ["DockerHub account", HUB],
                ["user-service", "talalnasirjappa/user-service:<build number>, :latest"],
                ["product-service", "talalnasirjappa/product-service:<build number>, :latest"],
                ["order-service", "talalnasirjappa/order-service:<build number>, :latest"],
                ["frontend", "talalnasirjappa/frontend:<build number>, :latest"],
            ], [4, 12.5]),
        ] + [("p", t) for t in RES.get("final_tags", [])] + [
            ("h2", "Completion status"),
        ] + [("p", t) for t in RES.get("status", ["This report is updated after every stage. See Section 9 for open problems."])]},
    ],
}
