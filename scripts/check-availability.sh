#!/bin/bash
# Sends one request every 0.5 s to the frontend and logs status + app version.
# Used during pod-kill and rolling-update demos to prove the app stays up.
# usage: check-availability.sh <seconds> [url]
DUR=${1:-60}; URL=${2:-http://192.168.49.2:30080/health}
end=$(( $(date +%s) + DUR )); ok=0; fail=0
while [ "$(date +%s)" -lt "$end" ]; do
  body=$(curl -s -m 2 -w ' %{http_code}' "$URL"); code=${body##* }
  ver=$(echo "$body" | grep -o '"version":"[^"]*"' | cut -d'"' -f4)
  if [ "$code" = "200" ]; then ok=$((ok+1)); else fail=$((fail+1)); fi
  echo "$(date +%T) HTTP $code version=${ver:-?}"
  sleep 0.5
done
total=$((ok+fail))
echo "AVAILABILITY: $ok/$total requests OK ($(awk "BEGIN{printf \"%.2f\", 100*$ok/$total}")%), failed=$fail"
