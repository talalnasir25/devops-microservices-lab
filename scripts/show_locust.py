"""Prints a Locust *_stats.csv file as a readable table. usage: python3 show_locust.py <locust_stats.csv>"""
import csv
import sys

rows = list(csv.DictReader(open(sys.argv[1])))
print("%-22s %9s %6s %8s %8s %8s %8s %8s" % ("Name", "Requests", "Fails", "Req/s", "Avg ms", "p50 ms", "p95 ms", "Max ms"))
for r in rows:
    print("%-22s %9s %6s %8.1f %8.0f %8s %8s %8.0f" % (r["Name"], r["Request Count"], r["Failure Count"], float(r["Requests/s"]),
          float(r["Average Response Time"]), r["50%"], r["95%"], float(r["Max Response Time"])))
