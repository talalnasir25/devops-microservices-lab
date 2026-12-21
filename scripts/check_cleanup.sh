#!/bin/bash
# Verifies that the Cleanup stage left nothing of the app or monitoring behind.
echo "### Check after the cleanup run:"
echo "App images inside Minikube (containerd): $(docker exec minikube crictl images | grep -c 'talalnasirjappa/')"
echo "App images on the server Docker:         $(docker images -q 'talalnasirjappa/*' | wc -l)"
echo "Helm releases:                           $(helm list -A -q | wc -l)"
echo "PersistentVolumes:                       $(kubectl get pv --no-headers 2>/dev/null | wc -l)"
echo; echo "### Namespaces now:"; kubectl get ns
echo; kubectl get ns microservices monitoring 2>&1
