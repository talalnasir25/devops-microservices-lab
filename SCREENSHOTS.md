# SCREENSHOTS

All images are real captures saved in `screenshots/`. I opened and checked every one: readable, correct, and no passwords, tokens or keys visible.
Web pages were captured with Playwright (visible Chromium), except 00-01, 00-02 and 01-02, which Talal took in Chrome. Terminal images are real commands run on the EC2 in a visible console window; the green first line is a label showing the command that ran there.
06-05 and 06-07b print logs **recorded during** the run, after it finished; 07-05 prints the Locust CSV of run E. Their captions say so.

| File | Lab requirement it proves | Caption |
|---|---|---|
| `00-01-aws-ec2-instance.png` | Infra: one m7i-flex.large Ubuntu 24.04 EC2 + Elastic IP (R2) | EC2 instance (m7i-flex.large, Ubuntu 24.04) running in ap-southeast-2 |
| `00-02-aws-security-group.png` | Infra: SG - owner IP only; 8080 also GitHub webhook IPs (R2) | Security group: owner IP only, plus GitHub webhook ranges on 8080 |
| `00-03-server-tools.png` | Infra: tools, 2 vCPU / 8 GB, swap, metrics-server (R2) | Server: Ubuntu 24.04, 2 vCPU, 4 GB swap, Docker, Java 21, Jenkins, Minikube, kubectl, Helm, metrics-server |
| `00-04-full-pipeline.png` | All stages green; 8a Cleanup skipped while RUN_CLEANUP off (R4) | Complete pipeline run #14 started by GitHub push: all stages green, Cleanup skipped (RUN_CLEANUP off) |
| `00-05-stage-view-all-builds.png` | 2d, 3c, 5e failures stop later stages; fixes go green | Stage view: demo failures #11–#13 stop at the failing stage; build #14 (all fixed) is green |
| `01-01-github-repo.png` | 1a GitHub repository (R10) | Public GitHub repository with the source code |
| `01-02-github-webhook.png` | 1c webhook deliveries | GitHub webhook recent deliveries: push events accepted by Jenkins (the one early ping failure is problem P3c) |
| `01-03-jenkins-started-by-push.png` | 1b / 1c build started by GitHub push | Build started automatically by the GitHub push |
| `01-04-jenkins-code-fetch-log.png` | 1d repo info, branch, checkout status | Code Fetch stage: repository, branch and checkout status |
| `02-01-jenkins-build-log.png` | 2a / 2b / 2c build each service in the Docker agent | Code Build stage installing dependencies in the Docker agent |
| `02-02-broken-build.png` | 2d broken build stops the pipeline | Failure demo 1 (build #11): a syntax error fails Code Build; all later stages are skipped |
| `03-01-unit-test-results.png` | 3a / 3b pytest results published | Test results published in Jenkins (20 = 15 unit + 5 Selenium tests) |
| `03-02-failing-unit-test.png` | 3c failing unit test stops the pipeline | Failure demo 2 (build #12): build passes (fix of demo 1), a unit test fails (assert 11.0 == 10.0), later stages skipped |
| `04-01-jenkins-docker-push.png` | 4b / 4c / 4d build, tag, push | Docker images built and pushed by Jenkins |
| `04-02-dockerhub-repos.png` | 4d images on DockerHub (R10) | The four repositories on DockerHub |
| `04-03-dockerhub-tags.png` | 4c / 4e build-number tag on DockerHub | Build-number tag 19 and latest (same digest) on DockerHub |
| `05-01-selenium-report.png` | 5c HTML report published | pytest-html Selenium report published in Jenkins: 5 passed, 0 failed (table body hidden by Jenkins' security sandbox, see P8) |
| `05-01b-selenium-junit.png` | 5a / 5b / 5c Selenium tests listed and passed | The 5 Selenium tests in Jenkins' test results, all passed |
| `05-02-selenium-failed.png` | 5e failing Selenium test stops deployment | Failure demo 3 (build #13): unit tests pass (fix of demo 2, 8.3), a Selenium test fails, deployment is skipped |
| `05-03-selenium-failure-screenshot.png` | 5d screenshot of the failed test | Browser screenshot saved automatically by the failed test: the page says "created" but the test expects "added" |
| `06-00-jenkins-deploy-log.png` | 4e / 6a.1 Kubernetes runs the same build tag | Deploy stage log: every Deployment runs the image tag of the same build (#14) |
| `06-00b-jenkins-deploy-resources.png` | 6a.2 / 6a.3 / 6a.4 Services, PVC/PV, smoke test | Deploy stage log: Services, HPA, PVC/PV and the smoke test |
| `06-01-k8s-resources.png` | 6a.1 / 6a.2 / 6b.1 Deployments, Services, HPA | Deployments, pods, Services and HPA in the microservices namespace |
| `06-02-k8s-pv-pvc.png` | 6a.3 PV + PVC bound and used | PersistentVolume and PersistentVolumeClaim bound |
| `06-03-app-web-page.png` | 6a.4 app accessible and working | The application running on Kubernetes |
| `06-04-persistence.png` | 6a.3 data survives a pod restart | Persistence test: the row survives deleting the PostgreSQL pod (PV/PVC) |
| `06-05-hpa-scaling.png` | 6b.1 / 6b.3 / 6b.4 replicas follow CPU; 7c.3 | Both HPAs scaling during the 250-user Locust run (log recorded every 15 s during the run, printed afterwards) |
| `06-06a-pod-kill-before-fix.png` | 6c.1 / 6c.2 / 6c.3 pod kill + recovery, before fix (R9) | Pod kill before the P4 fix: pods replaced automatically, 72/73 requests OK |
| `06-06b-pod-kill-after-fix.png` | 6c.1 / 6c.2 / 6c.3 pod kill + recovery, after P4 fix (R9) | Pod kill after the P4 fix: pods replaced automatically, 75/75 requests OK |
| `06-07-rolling-update.png` | 6d.1 / 6d.2 / 6d.3 v1 -> v2 rolling update with checker | Rolling update v1 → v2 by Jenkins (build #17) while the checker runs: 293/295 OK |
| `06-07b-rolling-update-after-fix.png` | 6d.3 availability during a rollout after the fix (R9) | Rolling update after the P4 fix (build #19): 644/644 OK (checker log printed after the run) |
| `06-08-app-v2.png` | 6d.2 updated version live | Application showing version v2 after the rolling update |
| `07-01-prometheus-targets.png` | 7a.1 / 7a.2 Prometheus collecting Kubernetes metrics | Prometheus targets: Kubernetes API server, nodes and cAdvisor |
| `07-01b-prometheus-app-targets.png` | 7a.2 app /metrics scraped | Prometheus scraping the /metrics endpoint of every app pod (5/5 up) |
| `07-02-grafana-datasource.png` | 7a.3 Prometheus as Grafana data source | Prometheus data source in Grafana: "Successfully queried the Prometheus API" |
| `07-03-grafana-dashboard.png` | 7a.4 / 7b.1-7b.4 dashboard panels (R7) | Grafana dashboard (last 3 hours): CPU, memory, replicas, restarts, availability, latency, throughput |
| `07-04-grafana-under-load.png` | 7c.2 / 7c.3 metrics under heavy load (R7) | Same dashboard live during the 250-user test after the fixes (both HPAs scaled up, 0 restarts) |
| `07-05-locust-results.png` | 7c.1 / 7c.2 / 7c.4 Locust results (R8) | Locust results of run E (250 users): 43,461 requests, 0 failures, p95 84 ms |
| `08-01-cleanup-parameter.png` | 8a RUN_CLEANUP parameter + delay setting | Build #21 parameters: RUN_CLEANUP on, CLEANUP_DELAY_MINUTES 5 |
| `08-01b-cleanup-build-stages.png` | 8a delay (Cleanup 5 min 24 s), all stages green | Build #21: all stages green, 8. Cleanup took 5 min 24 s (delay + deletions) |
| `08-02-cleanup-log.png` | 8b / 8c K8s resources, monitoring, PV/PVC removed | Cleanup log: Helm releases, monitoring namespace, HPAs, Deployments, Services, PVC, PV and namespace deleted |
| `08-03-after-cleanup.png` | 8b / 8c check after the run (found P10) | Check after build #21: no app namespaces, PV, Helm releases or server images; the Minikube image check failed (problem P10) |
| `08-04-minikube-images-removed.png` | 8b local app images removed (after the P10 fix) | After running the corrected crictl command by hand: 0 app images inside Minikube |
| `08-05-corrected-cleanup-log.png` | 8b corrected image cleanup in the pipeline (build #23) | Corrected Cleanup log (build #23): crictl rmi deletes the four :23 images in Minikube, "App images left inside Minikube: 0" |
| `08-05b-cleanup-build-stages.png` | 8a/8b/8c build #23 all green, Cleanup 2 min 19 s | Build #23: all stages green, 8. Cleanup 2 min 19 s |
| `08-06-after-corrected-cleanup.png` | 8b/8c nothing left after build #23 | Independent check after build #23: 0 app images in Minikube and on the server, 0 Helm releases, 0 PVs, no app namespaces |
