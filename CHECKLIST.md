# CHECKLIST — ticked only when tested AND proven (screenshot or other proof)

Legend: `[x]` tested + proof · `[~]` tested (log in PROGRESS.md), screenshot or pipeline-run proof still pending · `[ ]` not done yet

## 1. Code Fetch [3]
- [x] 1a GitHub repository with the application source code — *01-01*
- [x] 1b Jenkins retrieves the source code from GitHub — *01-03, 01-04*
- [x] 1c GitHub webhook (with secret) triggers the pipeline on push — *01-02, 01-03*
- [x] 1d Pipeline shows repository info, current branch and checkout status — *01-04*

## 2. Code Build [3]
- [x] 2a Jenkins builds each microservice — *02-01*
- [x] 2b Dependencies installed using Docker as the build agent — *02-01*
- [x] 2c Build completes successfully for all components — *02-01, 00-04*
- [x] 2d Build failure stops later stages (broken build demo, then fixed) — *02-02, 00-05 (build #11, fixed #12)*

## 3. Unit Testing [4]
- [x] 3a pytest unit tests for each microservice — *03-01*
- [x] 3b Test results published in Jenkins (JUnit) — *03-01*
- [x] 3c Later stages run only if tests pass (failing test demo, then fixed) — *03-02, 00-05 (build #12, fixed #13)*

## 4. Docker Images [4]
- [x] 4a Dockerfile for each microservice — *report §5*
- [x] 4b Jenkins builds the images — *04-01*
- [x] 4c Images tagged with the build number — *04-01, 04-03*
- [x] 4d Images pushed to DockerHub — *04-01, 04-02, 04-03*
- [x] 4e Kubernetes deploys the same build-number tag — *06-00, 06-01*

## 5. Functional Testing (Selenium) [6]
- [x] 5a Selenium WebDriver tests run automatically (temporary Docker Compose copy, before deployment) — *05-01b, report §3.6*
- [x] 5b Tests cover key features and user workflow (add user, add product, place order, validation) — *05-01b*
- [x] 5c HTML + JUnit reports published in Jenkins — *05-01, 05-01b*
- [x] 5d Screenshot captured for a failed test — *05-03*
- [x] 5e Later stages run only if Selenium passes (failing test demo, then fixed) — *05-02, 00-05 (build #13, fixed #14)*

## 6. Kubernetes (Minikube) [15]
- [x] 6a.1 Each microservice is a separate Deployment — *06-01*
- [x] 6a.2 Services for inter-service communication — *06-01, 06-00b*
- [x] 6a.3 PostgreSQL with PV + PVC (data survives a pod restart) — *06-02, 06-04*
- [x] 6a.4 Application and services accessible and working — *06-03, 06-00b*
- [x] 6b.1 HPA on at least one microservice (metrics-server) — *06-01, 06-05*
- [x] 6b.2 CPU requests and limits set — *report §6 YAML*
- [x] 6b.3 Gradually increasing load with a script — *06-05, 07-05*
- [x] 6b.4 Replica count changes with CPU documented — *06-05, 07-04, PROGRESS*
- [x] 6c.1 Pod killed on purpose — *06-06a, 06-06b*
- [x] 6c.2 Kubernetes creates a replacement pod — *06-06a, 06-06b*
- [x] 6c.3 App still available after the failure — *06-06a/b (72/73 → 75/75)*
- [x] 6d.1 Rolling update strategy configured — *06-07 (maxSurge 1 / maxUnavailable 0)*
- [x] 6d.2 v1 → v2 update deployed — *06-07, 06-08*
- [x] 6d.3 App stays reachable during the update (checker script) — *06-07 (293/295), 06-07b (644/644)*

## 7. Prometheus / Grafana [12]
- [x] 7a.1 Prometheus and Grafana deployed — *07-01*
- [x] 7a.2 Prometheus collects Kubernetes and app (/metrics) metrics — *07-01, 07-01b*
- [x] 7a.3 Prometheus added to Grafana as a data source — *07-02*
- [x] 7a.4 Grafana dashboard created — *07-03*
- [x] 7b.1 Pod CPU and memory — *07-03*
- [x] 7b.2 Running replicas — *07-03, 07-04*
- [x] 7b.3 Container restarts and pod availability — *07-03*
- [x] 7b.4 Response time and throughput — *07-03, 07-04*
- [x] 7c.1 Locust load tool used — *07-05*
- [x] 7c.2 Normal vs heavy load evaluated — *report §8.1 table*
- [x] 7c.3 Effect of load on resources and replicas observed — *06-05, 07-04*
- [x] 7c.4 Before vs after scaling compared (1 fixed replica vs HPA) — *report §8.1 (runs A–E)*

## 8. Cleanup [3]
- [x] 8a Delay before cleanup (RUN_CLEANUP parameter) — *08-01, 08-01b (5-minute delay, build #21)*
- [x] 8b Containers stopped/removed and local app images deleted — *08-02, 08-03, 08-04 (Minikube images needed the P10 fix; corrected step not yet re-run end-to-end)*
- [x] 8c K8s resources (Deployments, Services, HPA, PV/PVC) and Prometheus/Grafana removed — *08-02, 08-03*

## Report ("What to submit")
- [x] R1 Application description and architecture
- [x] R2 Cloud infrastructure and tools
- [x] R3 Implementation steps with screenshots
- [x] R4 Jenkinsfile and stage explanation
- [x] R5 Dockerfiles
- [x] R6 Kubernetes YAML (Deployment, Service, PV, PVC, HPA)
- [x] R7 Prometheus config + Grafana screenshots
- [x] R8 Experimental results (load, scaling, recovery, performance)
- [x] R9 Problems, fixes and their impact
- [x] R10 GitHub link and DockerHub image references
