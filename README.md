# Microservices CI/CD on AWS EC2 — Jenkins · Docker · Kubernetes (Minikube) · Prometheus · Grafana

CSC418 DevOps for Cloud Computing — Lab Final (Muhammad Talal Nasir, FA23-BSE-079)

**App "Mini Shop"**: three Python Flask microservices plus a web frontend and PostgreSQL.

| Component | Port | Role |
|---|---|---|
| `user-service` | 5001 | users (PostgreSQL) |
| `product-service` | 5002 | products (PostgreSQL), autoscaled by an HPA |
| `order-service` | 5003 | calls user and product services, computes the total and stores the order |
| `frontend` | 5000 | HTML page that calls all three services |
| `postgres` | 5432 | database on a PersistentVolume |

Every service exposes `/health` and Prometheus `/metrics` (`http_requests_total`, `http_request_duration_seconds`).

| Path | Contents |
|---|---|
| `Jenkinsfile` | 8-stage pipeline (fetch, build, unit tests, images, Selenium, K8s, monitoring, cleanup) |
| `services/*`, `frontend/` | source, unit tests, Dockerfiles |
| `tests/selenium/` | Selenium WebDriver functional tests |
| `docker-compose.test.yml` | temporary app copy used for Selenium before deployment |
| `k8s/` | Namespace, PV/PVC, Deployments, Services, HPA |
| `monitoring/` | Prometheus and Grafana Helm values and the dashboard |
| `load/locustfile.py` | Locust workload |
| `infra/`, `jenkins/`, `scripts/` | EC2 bootstrap, Jenkins configuration-as-code, helper scripts |

DockerHub images: `talalnasirjappa/{user-service,product-service,order-service,frontend}:<build number>`
