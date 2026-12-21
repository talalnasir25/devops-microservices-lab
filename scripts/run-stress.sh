#!/bin/bash
# Stress level (250 users, +2/s) to push one product-service replica past its CPU limit: fixed vs HPA.
NS=microservices; cd ~/lab
wait_idle() { while kubectl -n $NS get deploy product-service -o jsonpath='{.status.replicas}' | grep -qv '^1$'; do sleep 10; done; sleep 20; }
wait_idle
kubectl -n $NS delete hpa product-service-hpa --ignore-not-found
kubectl -n $NS scale deploy/product-service --replicas=1; kubectl -n $NS rollout status deploy/product-service
bash scripts/load-test.sh C-fixed-stress 250 2 4m
kubectl apply -f k8s/30-hpa.yaml
sleep 30; wait_idle
bash scripts/load-test.sh D-hpa-stress 250 2 4m
echo STRESS_DONE
