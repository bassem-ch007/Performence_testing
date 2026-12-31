"""Launch from WSL with python3 lab/tp1.py. Requires only the standard library."""
import csv
import datetime
import html
import json
import math
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import threading
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
os.environ["COMPOSE_PROFILES"] = "microservices"
DC = ["docker", "compose"]
PLAN = Path("lab/plans/tp1.jmx")


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def products():
    return json.loads(output(*DC, "exec", "-T", "product-service", "curl", "-fsS",
                             "http://localhost:8082/api/v1/products"))


STATS_FORMAT = "STAT|{{.Name}}|{{.CPUPerc}}|{{.MemUsage}}|{{.BlockIO}}|"


def monitor(proc, path):
    with path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp_ms", "container", "cpu_percent", "memory", "block_io"])
        count = skipped = 0
        for line in proc.stdout:
            # Ignore terminal refresh sequences around each delimited record.
            if "STAT|" not in line:
                continue
            fields = line.partition("STAT|")[2].split("|")
            if len(fields) < 5 or not fields[1].strip().endswith("%"):
                skipped += 1
                if skipped == 1:
                    print("Unexpected Docker stats record:", repr(line[:180]), file=sys.stderr)
                continue
            name, cpu, memory, io = fields[:4]
            count += 1
            writer.writerow([int(time.time()*1000), name, cpu.strip().rstrip("%"), memory, io])
            f.flush()
        print(f"Docker stats: {count} samples, {skipped} skipped")
        if not count:
            print("No Docker samples. Try lab/recover_metrics.py on the ZIP.", file=sys.stderr)


def summarize(folder, before, after):
    with (folder/"results.jtl").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise SystemExit("No samples. Check jmeter.log")
    labels = sorted(set(r["label"] for r in rows))
    valid = len(labels) == 3
    table = ""
    for label in labels + [None]:
        group = [r for r in rows if label is None or r["label"] == label]
        elapsed = sorted(int(r["elapsed"]) for r in group)
        errors = sum(r["success"] != "true" for r in group)
        n = len(group)
        p95 = elapsed[math.ceil(.95*n)-1]
        valid &= n == (300 if label is None else 100) and not errors
        name = html.escape(label or "Ensemble")
        print(f"{name}: {n} samples, {errors} failures, p95 {p95} ms")
        table += (f"<tr><td>{name}</td><td>{n}</td><td>{statistics.mean(elapsed):.1f}</td>"
                  f"<td>{p95}</td><td>{elapsed[-1]}</td><td>{errors}</td></tr>")
    start = min(int(r["timeStamp"]) for r in rows)
    end = max(int(r["timeStamp"])+int(r["elapsed"]) for r in rows)
    rate = len(rows)*1000/max(1,end-start)
    peak = max(int(r["allThreads"]) for r in rows)
    date = datetime.datetime.fromtimestamp(start/1000, datetime.timezone.utc)
    status = "300 requêtes réussies" if valid else "Campagne à vérifier"
    page = f"""<!doctype html><html lang="fr"><meta charset="utf-8">
<title>Atelier | TP1</title><style>
body{{font:16px/1.5 system-ui;color:black;margin:5% auto;width:90%;max-width:880px}}
h1{{font-size:36px;color:#a20e16;border-top:5px solid;padding-top:16px}}
h2,strong{{color:#006033}}table{{border-collapse:collapse;width:100%}}
td,th{{padding:9px 4px;border-bottom:1px solid black;text-align:right}}
td:first-child,th:first-child{{text-align:left}}tr:last-child{{font-weight:bold}}
</style><header>Bassem Charfi &nbsp; / &nbsp; FIGL3 A &nbsp; / &nbsp; {date:%d.%m.%Y · %H:%M UTC}</header>
<h1>TP1 · Le catalogue sous charge</h1>
<h2>01 &nbsp; Parcours simulé</h2>
<p>20 utilisateurs démarrent progressivement en 10 secondes. Chacun consulte le catalogue,
ouvre une fiche et crée un produit. Il répète ce parcours cinq fois sans pause imposée.</p>
<p>Produits actifs avant et après la campagne &nbsp; <strong>{before} → {after}</strong></p>
<h2>02 &nbsp; Mesures par opération</h2>
<table><tr><th>Opération</th><th>Requêtes</th><th>Moy. (ms)</th><th>P95 (ms)</th><th>Max (ms)</th><th>Échecs</th></tr>
{table}</table>
<p>Le P95 correspond au temps sous lequel se terminent au moins 95 % des requêtes, échecs inclus.</p>
<h2>03 &nbsp; Charge observée</h2>
<p>{status} · {rate:.2f} requêtes/s sur {(end-start)/1000:.2f} s · Pic observé de {peak} utilisateurs actifs.</p>
<p>Le générateur et le service partagent la même machine. La liste peut s’allonger au fil des créations.
Le nombre d’utilisateurs lancés ne garantit pas leur présence simultanée.</p></html>"""
    (folder/"synthese.html").write_text(page, encoding="utf-8")
    return valid


def main():
    subprocess.run(["bash", "lab/run", "smoke"], check=True)
    initial = products()
    if not initial:
        sys.exit("Empty catalogue. Run bash lab/run seed first.")
    product_id = initial[0]["id"]
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    folder = Path("lab/results") / ("tp1-"+stamp)
    folder.mkdir(parents=True)
    shutil.copy(PLAN, folder)
    meta = dict(commit=output("git","rev-parse","HEAD"), initial_count=len(initial),
                product_id=product_id, docker=output("docker","info","--format",
                "{{.NCPU}} CPUs / {{.MemTotal}} bytes / {{.ServerVersion}}"),
                compose=output(*DC,"version"))
    (folder/"environment.json").write_text(json.dumps(meta, indent=2))
    ids = output(*DC, "ps", "-q", "product-service", "postgres").split()
    if len(ids) != 2:
        sys.exit("Check product-service and postgres.")
    proc = subprocess.Popen(["docker","stats","--format",STATS_FORMAT,*ids],
                            stdout=subprocess.PIPE, text=True)
    worker = threading.Thread(target=monitor,args=(proc,folder/"resources.csv"))
    worker.start()
    target = folder.relative_to("lab")
    try:
        subprocess.run([*DC,"run","--rm","--user",f"{os.getuid()}:{os.getgid()}",
                        "jmeter","-n","-t","plans/tp1.jmx",f"-JproductId={product_id}",
                        "-l",str(target/"results.jtl"),"-j",str(target/"jmeter.log"),
                        "-e","-o",str(target/"html")],check=True)
    finally:
        proc.terminate()
        proc.wait()
        worker.join()
    try:
        final = len(products())
    except (subprocess.CalledProcessError, ValueError):
        final = "indisponible"
    valid = summarize(folder,len(initial),final)
    archive = folder.with_suffix(".zip")
    with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
        for path in folder.iterdir():
            if path.is_file() and path.suffix != ".log":
                z.write(path,path.name)
        if (folder/"html/statistics.json").exists():
            z.write(folder/"html/statistics.json","statistics.json")
    print("Upload:",archive)
    if not valid:
        sys.exit("Incomplete test or failed requests. Keep the archive for analysis.")


if __name__ == "__main__":
    main()
