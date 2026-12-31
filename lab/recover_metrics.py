"""Copy a TP1 or TP2 archive and add original Prometheus samples around the JTL interval."""
import csv
import io
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen
from zipfile import ZipFile, ZIP_DEFLATED

QUERIES = {
    "containers": '{job="cadvisor",name=~"product-service|postgres_db",__name__=~"container_cpu_usage_seconds_total|container_memory_working_set_bytes|container_fs_(reads|writes)_bytes_total"}',
    "application": '{container="product-service",__name__=~"process_cpu_usage|jvm_memory_used_bytes|hikaricp_connections_active|up"}',
}


def recover(src):
    with ZipFile(src) as z:
        jtl = next((name for name in ("requests.jtl", "results.jtl") if name in z.namelist()), None)
        if not jtl:
            sys.exit("No JTL in this archive. Select the completed run.")
        rows = list(csv.DictReader(io.StringIO(z.read(jtl).decode("utf-8-sig"))))
        if not rows:
            sys.exit("Empty JTL. Select the completed run.")
        start = min(int(r["timeStamp"]) for r in rows)
        end = max(int(r["timeStamp"]) + int(r["elapsed"]) for r in rows)
        data = {"start_ms":start, "end_ms":end, "padding_seconds":20}
        # A range vector preserves actual scrape timestamps. Do not interpolate.
        duration = (end-start)//1000 + 41
        for key, selector in QUERIES.items():
            params = urlencode({"query":selector + f"[{duration}s]", "time":end/1000+20})
            with urlopen("http://127.0.0.1:9090/api/v1/query?"+params, timeout=10) as response:
                series = json.load(response)["data"]["result"]
            data[key] = series
            n = sum(start <= t*1000 <= end for entry in series for t,v in entry["values"])
            print(f"{key}: {len(series)} series, {n} values inside run")
        if not any(data[k] for k in QUERIES):
            sys.exit(f"No matching samples. Upload the original file: {src}")
        dest = src.with_name(src.stem+"-metrics.zip")
        with ZipFile(dest,"w",ZIP_DEFLATED) as out:
            for name in z.namelist():
                if name != "prometheus.json":
                    out.writestr(name,z.read(name))
            out.writestr("prometheus.json",json.dumps(data,ensure_ascii=False))
        print("Upload:", dest)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 lab/recover_metrics.py lab/results/RUN.zip")
    recover(Path(sys.argv[1]))
