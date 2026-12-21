#!/bin/bash
# Kills application pods on purpose and shows Kubernetes replacing them while the app stays available.
NS=microservices
echo "### Pods before:"; kubectl -n $NS get pods -o wide
/bin/bash "$(dirname "$0")/check-availability.sh" 40 > /tmp/avail-fault.log &
CHK=$!
sleep 3
for app in frontend product-service; do
  P=$(kubectl -n $NS get pod -l app=$app -o jsonpath='{.items[0].metadata.name}')
  echo "### $(date +%T) Simulating a crash: deleting pod $P"
  kubectl -n $NS delete pod "$P" --wait=false
done
sleep 2; echo "### $(date +%T) Right after the kill:"; kubectl -n $NS get pods
for app in frontend product-service; do kubectl -n $NS rollout status deploy/$app --timeout=120s; done
echo "### $(date +%T) After recovery (new pod names, all Running):"; kubectl -n $NS get pods
kubectl -n $NS get deploy
wait $CHK
echo "### Availability check during the failure:"; grep -v "HTTP 200" /tmp/avail-fault.log | head; tail -1 /tmp/avail-fault.log
