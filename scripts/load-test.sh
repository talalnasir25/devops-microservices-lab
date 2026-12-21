#!/bin/bash
# Gradually increasing workload with Locust + replica/CPU sampling every 10 s.
# usage: load-test.sh <label> <users> <spawn_rate_per_s> <duration e.g. 4m>
set -e
LABEL=$1; USERS=$2; RATE=$3; DUR=$4
HOST=${TARGET:-http://192.168.49.2:30080}
OUT=~/lab/results/$LABEL; mkdir -p "$OUT"; NS=microservices
cd ~/lab
(
  while true; do
    echo "== $(date +%T) =="
    kubectl -n $NS get hpa product-service-hpa --no-headers 2>/dev/null || echo "HPA: none (fixed replicas)"
    kubectl -n $NS get deploy product-service --no-headers
    kubectl -n $NS top pods --no-headers 2>/dev/null | grep -E "product|frontend"
    sleep 10
  done
) > "$OUT/replicas.log" 2>&1 &
MON=$!
echo "Load test '$LABEL': $USERS users, +$RATE users/s, duration $DUR, target $HOST"
docker run --rm --network host -v ~/lab/load:/mnt/locust -v "$OUT":/out -u "$(id -u)" locustio/locust \
  -f /mnt/locust/locustfile.py --headless -u "$USERS" -r "$RATE" -t "$DUR" --host "$HOST" \
  --csv /out/locust --html /out/report.html --only-summary 2>&1 | tail -15
kill $MON
echo "Max product-service replicas seen: $(grep -E '^product-service ' "$OUT/replicas.log" | awk '{split($2,a,"/"); if(a[2]>m)m=a[2]} END{print m}')"
python3 - "$OUT/locust_stats.csv" <<'PY'
import csv, sys
for r in csv.DictReader(open(sys.argv[1])):
    if r["Name"] == "Aggregated":
        print(f"RESULT requests={r['Request Count']} failures={r['Failure Count']} rps={float(r['Requests/s']):.1f} "
              f"avg_ms={float(r['Average Response Time']):.0f} p50_ms={r['50%']} p95_ms={r['95%']} max_ms={float(r['Max Response Time']):.0f}")
PY
