// CI/CD pipeline: GitHub -> build -> unit tests -> Docker images -> Selenium -> Kubernetes -> monitoring -> cleanup
pipeline {
    agent any

    parameters {
        booleanParam(name: 'RUN_CLEANUP', defaultValue: false,
                     description: 'Run the Cleanup stage at the end (after the delay below). Keep OFF while working.')
        string(name: 'CLEANUP_DELAY_MINUTES', defaultValue: '5',
               description: 'Minutes to wait before cleanup, to allow application and monitoring verification.')
    }

    options {
        timestamps()
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '30'))
        timeout(time: 90, unit: 'MINUTES')
    }

    triggers { githubPush() }   // started by the GitHub webhook

    environment {
        DOCKERHUB_USER = 'talalnasirjappa'
        IMAGE_TAG      = "${env.BUILD_NUMBER}"     // every image is tagged with the Jenkins build number
        K8S_NS         = 'microservices'
        PIP_CACHE_DIR  = "${env.WORKSPACE}/.pip-cache"
    }

    stages {
        stage('1. Code Fetch') {
            steps {
                checkout scm
                script { env.APP_VERSION = readFile('VERSION').trim() }
                sh '''
                    echo "===== Repository information ====="
                    echo "Repository URL : $(git config --get remote.origin.url)"
                    echo "Branch         : ${GIT_BRANCH}"
                    echo "Commit         : $(git rev-parse HEAD)"
                    git log -1 --pretty=format:'Author         : %an%nDate           : %ad%nMessage        : %s%n'
                    echo "App version    : ${APP_VERSION}"
                    echo "===== Checkout status ====="
                    git status
                    rm -rf reports && mkdir -p reports/screenshots
                '''
            }
        }

        stage('2. Code Build') {
            agent {
                docker { image 'python:3.12-slim'; reuseNode true; args '-e HOME=/tmp' }   // Docker is the build agent
            }
            steps {
                sh '''
                    set -e
                    for dir in services/user-service services/product-service services/order-service frontend; do
                        name=$(basename "$dir")
                        echo "===== Building ${name} ====="
                        python -m venv ".venv/${name}"
                        ".venv/${name}/bin/pip" install --quiet -r "${dir}/requirements.txt" -r requirements-test.txt
                        ".venv/${name}/bin/python" -m compileall -q "${dir}"
                        echo "${name}: dependencies installed and source compiled OK"
                    done
                '''
            }
        }

        stage('3. Unit Tests') {
            agent {
                docker { image 'python:3.12-slim'; reuseNode true; args '-e HOME=/tmp' }
            }
            steps {
                sh '''
                    set -e
                    for dir in services/user-service services/product-service services/order-service frontend; do
                        name=$(basename "$dir")
                        echo "===== pytest ${name} ====="
                        (cd "$dir" && "${WORKSPACE}/.venv/${name}/bin/python" -m pytest -v \
                            --junitxml="${WORKSPACE}/reports/unit-${name}.xml"; rc=$?; rm -f *.db; exit $rc)
                    done
                '''
            }
            post {
                always { junit testResults: 'reports/unit-*.xml', allowEmptyResults: true }
            }
        }

        stage('4. Docker Images') {
            steps {
                sh '''
                    set -e
                    for dir in services/user-service services/product-service services/order-service frontend; do
                        name=$(basename "$dir")
                        docker build --label app=devops-labfinal \
                            -t "${DOCKERHUB_USER}/${name}:${IMAGE_TAG}" -t "${DOCKERHUB_USER}/${name}:latest" "$dir"
                    done
                    docker images --filter label=app=devops-labfinal --format 'table {{.Repository}}\t{{.Tag}}\t{{.Size}}'
                '''
                withCredentials([usernamePassword(credentialsId: 'dockerhub-creds',
                                                  usernameVariable: 'DH_USER', passwordVariable: 'DH_TOKEN')]) {
                    sh '''
                        set -e
                        echo "$DH_TOKEN" | docker login -u "$DH_USER" --password-stdin
                        for name in user-service product-service order-service frontend; do
                            docker push "${DOCKERHUB_USER}/${name}:${IMAGE_TAG}"
                            docker push "${DOCKERHUB_USER}/${name}:latest"
                        done
                        docker logout
                    '''
                }
            }
        }

        stage('5. Functional Tests (Selenium)') {
            environment {
                COMPOSE_PROJECT_NAME = "ft${env.BUILD_NUMBER}"   // temporary copy of the app
            }
            steps {
                sh '''
                    set -e
                    export HOST_UID_GID="$(id -u):$(id -g)"
                    export POSTGRES_PASSWORD="$(openssl rand -hex 16)"
                    docker compose -f docker-compose.test.yml up -d --wait --wait-timeout 300
                    docker compose -f docker-compose.test.yml ps
                    docker compose -f docker-compose.test.yml run --rm --build selenium-tests
                '''
            }
            post {
                always {
                    sh 'POSTGRES_PASSWORD=x docker compose -f docker-compose.test.yml --profile test down -v --rmi local || true'
                    junit testResults: 'reports/selenium-junit.xml', allowEmptyResults: true
                    publishHTML(target: [reportDir: 'reports', reportFiles: 'selenium-report.html',
                                         reportName: 'Selenium Report', keepAll: true,
                                         alwaysLinkToLastBuild: true, allowMissing: true])
                    archiveArtifacts artifacts: 'reports/screenshots/*.png', allowEmptyArchive: true
                }
            }
        }

        stage('6. Deploy to Kubernetes') {
            steps {
                sh '''
                    set -e
                    kubectl apply -f k8s/00-namespace.yaml
                    kubectl -n "$K8S_NS" get secret postgres-secret >/dev/null 2>&1 || \
                        kubectl -n "$K8S_NS" create secret generic postgres-secret \
                            --from-literal=POSTGRES_PASSWORD="$(openssl rand -hex 16)"
                    for f in k8s/*.yaml; do
                        sed -e "s|DOCKERHUB_USER|${DOCKERHUB_USER}|g" -e "s|IMAGE_TAG|${IMAGE_TAG}|g" \
                            -e "s|APP_VERSION_VALUE|${APP_VERSION}|g" "$f" | kubectl apply -f -
                    done
                    for d in postgres user-service product-service order-service frontend; do
                        kubectl -n "$K8S_NS" rollout status "deploy/$d" --timeout=300s
                    done
                    echo "===== Deployed images (tag must be ${IMAGE_TAG}) ====="
                    kubectl -n "$K8S_NS" get deploy -o custom-columns='DEPLOYMENT:.metadata.name,IMAGE:.spec.template.spec.containers[0].image,READY:.status.readyReplicas'
                    kubectl -n "$K8S_NS" get pods,svc,hpa,pvc -o wide
                    kubectl get pv
                    NODE_IP=$(kubectl get nodes -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}')
                    echo "Smoke test: http://${NODE_IP}:30080/health"
                    curl -sf "http://${NODE_IP}:30080/health"
                '''
            }
        }

        stage('7. Monitoring (Prometheus & Grafana)') {
            steps {
                sh '''
                    set -e
                    helm repo add prometheus-community https://prometheus-community.github.io/helm-charts --force-update
                    helm repo add grafana https://grafana.github.io/helm-charts --force-update
                    kubectl create namespace monitoring --dry-run=client -o yaml | kubectl apply -f -
                    kubectl -n monitoring get secret grafana-admin >/dev/null 2>&1 || \
                        kubectl -n monitoring create secret generic grafana-admin \
                            --from-literal=admin-user=admin --from-literal=admin-password="$(openssl rand -hex 12)"
                    kubectl -n monitoring create configmap grafana-lab-dashboard \
                        --from-file=microservices.json=monitoring/grafana-dashboard.json --dry-run=client -o yaml | kubectl apply -f -
                    helm upgrade --install prometheus prometheus-community/prometheus -n monitoring \
                        -f monitoring/prometheus-values.yaml --wait --timeout 10m
                    helm upgrade --install grafana grafana/grafana -n monitoring \
                        -f monitoring/grafana-values.yaml --wait --timeout 10m
                    kubectl -n monitoring get pods,svc
                '''
            }
        }

        stage('8. Cleanup') {
            when { expression { return params.RUN_CLEANUP } }
            steps {
                echo "Waiting ${params.CLEANUP_DELAY_MINUTES} minute(s) before cleanup so the app and dashboards can be verified..."
                sleep time: params.CLEANUP_DELAY_MINUTES.toInteger(), unit: 'MINUTES'
                sh '''
                    set +e
                    echo "===== Removing Prometheus and Grafana ====="
                    helm uninstall grafana prometheus -n monitoring
                    kubectl delete namespace monitoring --wait=true
                    echo "===== Removing application Kubernetes resources ====="
                    kubectl -n "$K8S_NS" delete hpa --all
                    kubectl -n "$K8S_NS" delete deployment,service --all --wait=true
                    kubectl -n "$K8S_NS" delete pvc --all --wait=true
                    kubectl delete pv postgres-pv --wait=true
                    kubectl delete namespace "$K8S_NS" --wait=true
                    docker exec minikube rm -rf /data/postgres
                    echo "===== Removing application containers and local images ====="
                    for img in $(docker images --format '{{.Repository}}:{{.Tag}}' | grep "^${DOCKERHUB_USER}/"); do
                        docker ps -aq --filter "ancestor=$img" | xargs -r docker rm -f
                    done
                    docker ps -aq --filter label=app=devops-labfinal | xargs -r docker rm -f
                    docker images --format '{{.ID}}' "${DOCKERHUB_USER}/*" | sort -u | xargs -r docker rmi -f
                    # Minikube's node uses containerd (not Docker), so its cached app images are removed with crictl
                    for ref in $(docker exec minikube crictl images | awk -v u="docker.io/${DOCKERHUB_USER}/" 'index($1,u)==1 {print $1":"$2}'); do
                        docker exec minikube crictl rmi "$ref" 2>/dev/null   # tags sharing one image are removed together
                    done
                    echo "App images left inside Minikube: $(docker exec minikube crictl images | grep -c "${DOCKERHUB_USER}/")"
                    echo "===== After cleanup ====="
                    kubectl get all,pvc -A | grep -E "microservices|monitoring" || echo "No application or monitoring resources left"
                    kubectl get pv
                    docker images "${DOCKERHUB_USER}/*"
                    docker exec minikube crictl images | grep "${DOCKERHUB_USER}/" || echo "No app images inside Minikube"
                    docker ps -a
                '''
            }
        }
    }

    post {
        success { echo "Pipeline OK: images ${DOCKERHUB_USER}/*:${IMAGE_TAG} deployed." }
        failure { echo 'Pipeline FAILED: later stages were skipped.' }
    }
}
