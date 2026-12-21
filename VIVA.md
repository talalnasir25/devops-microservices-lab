# VIVA — questions and answers about my project

Short, simple answers based on what I actually built and measured.

## The application

**1. What is your application?**
"Mini Shop": three Python Flask microservices (user, product, order), a Flask web frontend, and a PostgreSQL database.

**2. How do the microservices depend on each other?**
To place an order, order-service calls user-service to check the user and product-service to get the price, then saves the order. The frontend calls all three.

**3. How do they find each other in Kubernetes?**
Through Kubernetes Services. For example, order-service calls `http://user-service:5001`, and the Service name resolves through cluster DNS.

**4. What does `/metrics` give you?**
Two Prometheus metrics from every service: `http_requests_total` (a counter, for throughput) and `http_request_duration_seconds` (a histogram, for response time).

**5. Why Gunicorn with 1 worker and 4 threads?**
With one worker there is one metrics registry per pod, so Prometheus counters are correct. Threads still let the pod serve several requests at once.

## Cloud and tools

**6. Where does everything run?**
On one AWS EC2 m7i-flex.large (2 vCPU, 8 GB RAM), Ubuntu 24.04, in ap-southeast-2. us-east-1 was blocked by an AWS Organizations policy on my account.

**7. How did you secure the server?**
The security group opens SSH, the app, Grafana and Prometheus only to my own IP. Jenkins (8080) is open to my IP and GitHub's webhook IP ranges. No passwords or keys are stored in Git.

**8. Why add swap?**
8 GB RAM has to hold Jenkins, Minikube, Prometheus, Grafana and the Selenium browser. 4 GB of swap protects against running out of memory.

**9. How do you reach Minikube from outside?**
Minikube's IP is private to the server, so nginx on the host forwards port 80 to the frontend NodePort 30080, 3000 to Grafana and 9090 to Prometheus.

## Jenkins pipeline

**10. Name the stages.**
1 Code Fetch, 2 Code Build, 3 Unit Tests, 4 Docker Images, 5 Functional Tests (Selenium), 6 Deploy to Kubernetes, 7 Monitoring, 8 Cleanup.

**11. How is the pipeline triggered?**
By a GitHub webhook on every push. The webhook uses a shared secret, so Jenkins only accepts genuine GitHub calls.

**12. What does "Docker as the build agent" mean?**
The build and unit-test stages run inside a `python:3.12-slim` container, so the Jenkins server needs no Python packages.

**13. How do you prove that a failure stops the pipeline?**
I pushed three deliberate failures. A syntax error failed Build (#11), a wrong order total failed Unit Tests (#12), and a changed message failed Selenium (#13). Each time, the later stages were skipped. Build #14 fixed everything and was green.

**14. How are images tagged?**
With the Jenkins build number (and `latest`). The deploy stage replaces `IMAGE_TAG` in the YAML with the same number, so Kubernetes runs exactly the tested image.

**15. Where does Selenium run?**
Before deployment, against a temporary copy of the app started with Docker Compose (PostgreSQL, the 4 new images and a Chrome container). The copy is removed afterwards.

**16. How is the DockerHub token kept secret?**
It is a Jenkins credential, used with `withCredentials` and `docker login --password-stdin`. Jenkins masks it as `****` in the log.

## Kubernetes

**17. How is the database data kept?**
PostgreSQL uses a PersistentVolumeClaim bound to a PersistentVolume. I deleted the PostgreSQL pod, and the new pod still had the same row.

**18. How does the HPA work?**
metrics-server measures pod CPU. When the average goes above the target (50% for product-service, 60% for frontend), the HPA adds replicas, and it removes them when the load drops.

**19. Why do requests and limits matter?**
The HPA percentage is measured against the CPU request. The limit stops one pod from taking the whole node.

**20. What happened when you killed a pod?**
The Deployment created a replacement within seconds. Before my fix, 1–2 requests out of about 73 timed out. After adding a preStop drain and 2 minimum replicas, the result was 75/75 (100%).

**21. How does the rolling update stay available?**
`maxSurge: 1, maxUnavailable: 0` plus readiness probes, so a new pod must be ready before an old one goes. v1 → v2 gave 293/295 OK. After the preStop fix, a full rollout gave 644/644 (100%).

## Monitoring and performance

**22. What does the Grafana dashboard show?**
Pod CPU and memory, replicas per deployment and per HPA, container restarts, pod availability, request throughput, p95 and average response time, and 5xx errors.

**23. What load tests did you run?**
Locust at 20 users (normal), 100 users (heavy) and 250 users (stress), each with 1 fixed replica and with the HPA.

**24. What bottleneck did you find?**
At 250 users the frontend pods were stuck at their 300m CPU limit, so scaling only product-service did not help (p95 250–330 ms).

**25. How did you fix it, and what was the result?**
I added a frontend HPA, raised its CPU limit to 500m and reused HTTP connections. The same test gave p95 84 ms, 181 req/s and 0 failures.

**26. What would you do with more time or budget?**
Use a real multi-node cluster (more CPU for scaling), run Locust from a separate machine, and use HTTPS with a domain for Jenkins and Grafana.

## Cleanup

**27. What does the Cleanup stage do?**
It runs only when `RUN_CLEANUP` is on. It waits `CLEANUP_DELAY_MINUTES`, then removes Grafana/Prometheus, the app Deployments, Services, HPAs, PVC and PV, the app containers and the local app images. It does not delete the EC2, GitHub or DockerHub. In my final run (build #21) it waited 5 minutes and then removed everything in 24 seconds.

**28. Did the cleanup work first time?**
Almost. The check afterwards showed app images still cached inside Minikube, because this Minikube uses containerd, not Docker, so `docker rmi` inside it did nothing. I changed the step to `crictl rmi`, ran it once by hand, and 0 app images were left. The corrected step has not yet been re-run end-to-end in Jenkins.
