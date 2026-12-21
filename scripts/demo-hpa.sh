#!/bin/bash
# Runs a Locust load test and prints how both HPAs reacted (sampled every 15 s).
# usage: demo-hpa.sh <label> <users> <spawn_rate> <duration>
NS=microservices; LABEL=$1; cd "$(dirname "$0")/.."
T=/tmp/hpa-$LABEL.log; : > $T
( while true; do
    P=$(kubectl -n $NS get hpa product-service-hpa --no-headers | awk '{print $4, $7}')
    F=$(kubectl -n $NS get hpa frontend-hpa --no-headers 2>/dev/null | awk '{print $4, $7}')
    echo "$(date +%T)  product-service: cpu ${P% *} replicas ${P#* }   frontend: cpu ${F% *} replicas ${F#* }" >> $T
    sleep 15
  done ) &
S=$!
bash scripts/load-test.sh "$@" 2>&1 | grep -E "Load test|RESULT|Max product"
kill $S
echo "### HPA timeline (sampled every 15 s during the test):"
cat $T
echo "### Final:"; kubectl -n $NS get hpa
