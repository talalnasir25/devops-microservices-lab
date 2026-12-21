#!/bin/bash
# Rolling update proof: starts an availability checker (1 request / 0.5 s), waits until Jenkins
# rolls the frontend to the new version, then shows the rollout and the checker's summary.
# usage: demo-rolling-update.sh <new_version e.g. v2> [checker seconds]
NS=microservices; NEW=$1; DUR=${2:-420}
cd "$(dirname "$0")/.."
LOG=/tmp/avail-rolling.log
echo "### Current frontend: $(kubectl -n $NS get deploy frontend -o jsonpath='{.spec.template.spec.containers[0].image}')  strategy: $(kubectl -n $NS get deploy frontend -o jsonpath='{.spec.strategy.rollingUpdate}')"
bash scripts/check-availability.sh "$DUR" > $LOG &
CHK=$!
echo "### $(date +%T) Checker started. Waiting for the Jenkins pipeline to deploy $NEW ..."
until kubectl -n $NS get deploy frontend -o jsonpath='{.spec.template.spec.containers[0].env[?(@.name=="APP_VERSION")].value}' | grep -qx "$NEW"; do sleep 2; done
echo "### $(date +%T) Rolling update started: $(kubectl -n $NS get deploy frontend -o jsonpath='{.spec.template.spec.containers[0].image}')"
kubectl -n $NS rollout status deploy/frontend --timeout=300s
kubectl -n $NS rollout history deploy/frontend | tail -4
kubectl -n $NS get pods -l app=frontend
sleep 15; kill $CHK 2>/dev/null; wait $CHK 2>/dev/null
ok=$(grep -c "HTTP 200" $LOG); total=$(grep -c "HTTP" $LOG)
echo "### Checker output around the switch (first $NEW answers):"
grep -n -m1 "version=$NEW" $LOG | cut -d: -f1 | { read n; sed -n "$((n-4)),$((n+3))p" $LOG; }
echo "### Responses by version: $(grep -o 'version=[^ ]*' $LOG | sort | uniq -c | tr '\n' ' ')"
echo "### AVAILABILITY DURING ROLLING UPDATE: $ok/$total requests HTTP 200, non-200: $(grep -v 'HTTP 200' $LOG | grep -c HTTP)"
