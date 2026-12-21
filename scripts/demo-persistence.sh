#!/bin/bash
# Proves PostgreSQL data on the PV/PVC survives a pod restart.
set -e
NS=microservices
psql() { kubectl -n $NS exec deploy/postgres -- psql -U appuser -d appdb -c "$1"; }
NAME="persist-test-$(date +%H%M%S)"
echo "### 1. Add a user through the app (frontend -> user-service -> PostgreSQL)"
curl -s -o /dev/null -w "POST /users -> HTTP %{http_code}\n" -X POST http://192.168.49.2:30080/users -d "name=$NAME" -d "email=$NAME@example.com"
psql "SELECT id, name, email FROM users WHERE name='$NAME';"
OLD=$(kubectl -n $NS get pod -l app=postgres -o jsonpath='{.items[0].metadata.name}')
echo "### 2. Delete the PostgreSQL pod: $OLD"
kubectl -n $NS delete pod "$OLD" --wait=true
kubectl -n $NS rollout status deploy/postgres --timeout=120s
kubectl -n $NS wait --for=condition=ready pod -l app=postgres --timeout=120s
echo "### 3. New pod: $(kubectl -n $NS get pod -l app=postgres -o jsonpath='{.items[0].metadata.name}')"
kubectl -n $NS get pvc postgres-pvc
echo "### 4. Same row is still there after the restart:"
psql "SELECT id, name, email FROM users WHERE name='$NAME';"
