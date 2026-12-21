#!/bin/bash
# EC2 bootstrap for the DevOps lab (Ubuntu 24.04, m7i-flex.large: 2 vCPU / 8 GB)
set -euxo pipefail
exec > >(tee -a /var/log/lab-bootstrap.log) 2>&1
export DEBIAN_FRONTEND=noninteractive

# 1) 4 GB swap (server only has 8 GB RAM)
if [ ! -f /swapfile ]; then
  fallocate -l 4G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
  echo '/swapfile none swap sw 0 0' >> /etc/fstab
  sysctl -w vm.swappiness=10 && echo 'vm.swappiness=10' > /etc/sysctl.d/99-swap.conf
fi

# A stale Jenkins repo entry from an earlier failed run would make the first apt-get update fail
rm -f /etc/apt/sources.list.d/jenkins.list
apt-get update -y
apt-get install -y ca-certificates curl gnupg git unzip jq nginx fontconfig openjdk-21-jre-headless conntrack

# 2) Docker CE + compose plugin
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu noble stable" > /etc/apt/sources.list.d/docker.list
# 3) Jenkins LTS
curl -fsSL https://pkg.jenkins.io/debian-stable/jenkins.io-2026.key -o /etc/apt/keyrings/jenkins.asc
echo "deb [signed-by=/etc/apt/keyrings/jenkins.asc] https://pkg.jenkins.io/debian-stable binary/" > /etc/apt/sources.list.d/jenkins.list
apt-get update -y
apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
# Jenkins is installed but kept stopped until plugins + config-as-code are in place
mkdir -p /etc/systemd/system/jenkins.service.d
cat > /etc/systemd/system/jenkins.service.d/override.conf <<'CONF'
[Service]
Environment="JAVA_OPTS=-Djava.awt.headless=true -Djenkins.install.runSetupWizard=false -Xmx768m"
Environment="CASC_JENKINS_CONFIG=/var/lib/jenkins/casc.yaml"
CONF
apt-get install -y jenkins
systemctl stop jenkins || true
usermod -aG docker jenkins
usermod -aG docker ubuntu

# 4) kubectl, minikube, helm
KVER=$(curl -fsSL https://dl.k8s.io/release/stable.txt)
curl -fsSLo /usr/local/bin/kubectl "https://dl.k8s.io/release/${KVER}/bin/linux/amd64/kubectl" && chmod +x /usr/local/bin/kubectl
curl -fsSLo /usr/local/bin/minikube https://storage.googleapis.com/minikube/releases/latest/minikube-linux-amd64 && chmod +x /usr/local/bin/minikube
curl -fsSL https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash

# 5) Start Minikube as the ubuntu user (docker driver) + metrics-server for HPA
sudo -u ubuntu -H sg docker -c "minikube start --driver=docker --cpus=2 --memory=4500mb --disk-size=20g"
sudo -u ubuntu -H sg docker -c "minikube addons enable metrics-server"

# Give Jenkins its own kubeconfig with embedded certs
mkdir -p /var/lib/jenkins/.kube
sudo -u ubuntu -H kubectl config view --flatten --minify > /var/lib/jenkins/.kube/config
chown -R jenkins:jenkins /var/lib/jenkins/.kube && chmod 600 /var/lib/jenkins/.kube/config

echo BOOTSTRAP_DONE
