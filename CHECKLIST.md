# CHECKLIST — ticked only when tested AND proven (screenshot or other proof)

Legend: `[x]` tested + proof · `[~]` tested (log in PROGRESS.md), screenshot or pipeline-run proof still pending · `[ ]` not done yet

## 1. Code Fetch [3]
- [~] 1a GitHub repository with the application source code
- [~] 1b Jenkins retrieves the source code from GitHub
- [~] 1c GitHub webhook (with secret) triggers the pipeline on push
- [~] 1d Pipeline shows repository info, current branch and checkout status

## 2. Code Build [3]
- [~] 2a Jenkins builds each microservice
- [~] 2b Dependencies installed using Docker as the build agent
- [~] 2c Build completes successfully for all components
- [ ] 2d Build failure stops later stages (broken build demo, then fixed)

## 3. Unit Testing [4]
- [~] 3a pytest unit tests for each microservice
- [~] 3b Test results published in Jenkins (JUnit)
- [ ] 3c Later stages run only if tests pass (failing test demo, then fixed)

## 4. Docker Images [4]
- [~] 4a Dockerfile for each microservice
- [~] 4b Jenkins builds the images
- [~] 4c Images tagged with the build number
- [ ] 4d Images pushed to DockerHub
- [ ] 4e Kubernetes deploys the same build-number tag

## 5. Functional Testing (Selenium) [6]
- [~] 5a Selenium WebDriver tests run automatically (temporary Docker Compose copy, before deployment)
- [~] 5b Tests cover key features and user workflow (add user, add product, place order, validation)
- [ ] 5c HTML + JUnit reports published in Jenkins
- [ ] 5d Screenshot captured for a failed test
- [ ] 5e Later stages run only if Selenium passes (failing test demo, then fixed)

## 6. Kubernetes (Minikube) [15]
- [~] 6a.1 Each microservice is a separate Deployment
- [~] 6a.2 Services for inter-service communication
- [~] 6a.3 PostgreSQL with PV + PVC (data survives a pod restart)
- [~] 6a.4 Application and services accessible and working
- [~] 6b.1 HPA on at least one microservice (metrics-server)
- [~] 6b.2 CPU requests and limits set
- [~] 6b.3 Gradually increasing load with a script
- [~] 6b.4 Replica count changes with CPU documented
- [~] 6c.1 Pod killed on purpose
- [~] 6c.2 Kubernetes creates a replacement pod
- [~] 6c.3 App still available after the failure
- [~] 6d.1 Rolling update strategy configured
- [ ] 6d.2 v1 → v2 update deployed
- [ ] 6d.3 App stays reachable during the update (checker script)

## 7. Prometheus / Grafana [12]
- [~] 7a.1 Prometheus and Grafana deployed
- [~] 7a.2 Prometheus collects Kubernetes and app (/metrics) metrics
- [~] 7a.3 Prometheus added to Grafana as a data source
- [~] 7a.4 Grafana dashboard created
- [~] 7b.1 Pod CPU and memory
- [~] 7b.2 Running replicas
- [~] 7b.3 Container restarts and pod availability
- [~] 7b.4 Response time and throughput
- [~] 7c.1 Locust load tool used
- [~] 7c.2 Normal vs heavy load evaluated
- [~] 7c.3 Effect of load on resources and replicas observed
- [~] 7c.4 Before vs after scaling compared (1 fixed replica vs HPA)

## 8. Cleanup [3]
- [~] 8a Delay before cleanup (RUN_CLEANUP parameter)
- [ ] 8b Containers stopped/removed and local app images deleted
- [ ] 8c K8s resources (Deployments, Services, HPA, PV/PVC) and Prometheus/Grafana removed

## Report ("What to submit")
- [ ] R1 Application description and architecture
- [ ] R2 Cloud infrastructure and tools
- [ ] R3 Implementation steps with screenshots
- [ ] R4 Jenkinsfile and stage explanation
- [ ] R5 Dockerfiles
- [ ] R6 Kubernetes YAML (Deployment, Service, PV, PVC, HPA)
- [ ] R7 Prometheus config + Grafana screenshots
- [ ] R8 Experimental results (load, scaling, recovery, performance)
- [ ] R9 Problems, fixes and their impact
- [ ] R10 GitHub link and DockerHub image references
