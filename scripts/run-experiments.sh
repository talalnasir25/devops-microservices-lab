#!/bin/bash
# Phase A: product-service fixed at 1 replica (HPA removed). Phase B: HPA enabled (1-5 replicas).
# Each phase: normal load (20 users) then heavy load (100 users, +1 user/s gradual ramp).
NS=microservices; cd ~/lab
wait_idle() { while kubectl -n $NS get deploy product-service -o jsonpath='{.status.replicas}' | grep -qv '^1$'; do sleep 10; done; sleep 20; }
echo "### PHASE A: fixed 1 replica"
kubectl -n $NS delete hpa product-service-hpa --ignore-not-found
kubectl -n $NS scale deploy/product-service --replicas=1; kubectl -n $NS rollout status deploy/product-service
bash scripts/load-test.sh A-fixed-normal 20 2 3m
sleep 30
bash scripts/load-test.sh A-fixed-heavy 100 1 4m
echo "### PHASE B: HPA enabled"
kubectl apply -f k8s/30-hpa.yaml
sleep 30; wait_idle
bash scripts/load-test.sh B-hpa-normal 20 2 3m
wait_idle
bash scripts/load-test.sh B-hpa-heavy 100 1 4m
echo "### Scale-down after load:"; sleep 90; kubectl -n $NS get hpa,deploy/product-service
echo EXPERIMENTS_DONE
