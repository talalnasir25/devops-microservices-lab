#!/bin/bash
# Installs Jenkins plugins and applies configuration-as-code. Run on the server as root.
# Secrets are generated here and stay on the server (mode 600), never in Git.
set -euo pipefail
SECRETS=/var/lib/jenkins/casc-secrets
install -d -o jenkins -g jenkins -m 700 "$SECRETS"
[ -s "$SECRETS/jenkins-admin-password" ] || openssl rand -hex 12 > "$SECRETS/jenkins-admin-password"
[ -s "$SECRETS/github-webhook-secret" ] || openssl rand -hex 20 > "$SECRETS/github-webhook-secret"
chown jenkins:jenkins "$SECRETS"/* && chmod 600 "$SECRETS"/*

grep -q '^Environment="SECRETS=' /etc/systemd/system/jenkins.service.d/override.conf || \
  echo "Environment=\"SECRETS=$SECRETS\"" >> /etc/systemd/system/jenkins.service.d/override.conf

cp /tmp/jenkins/casc.yaml /var/lib/jenkins/casc.yaml && chown jenkins:jenkins /var/lib/jenkins/casc.yaml

PM=/opt/jenkins-plugin-manager.jar
if [ ! -f "$PM" ]; then
  url=$(curl -fsSL https://api.github.com/repos/jenkinsci/plugin-installation-manager-tool/releases/latest | jq -r '.assets[] | select(.name|endswith(".jar")) | .browser_download_url' | head -1)
  curl -fsSL "$url" -o "$PM"
fi
java -jar "$PM" --war /usr/share/java/jenkins.war --plugin-download-directory /var/lib/jenkins/plugins \
     --plugin-file /tmp/jenkins/plugins.txt --verbose 2>&1 | tail -5
chown -R jenkins:jenkins /var/lib/jenkins/plugins
systemctl daemon-reload
systemctl enable jenkins
systemctl restart jenkins
for i in $(seq 1 60); do curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/login | grep -q 200 && break; sleep 5; done
echo "Jenkins HTTP: $(curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/login)"
