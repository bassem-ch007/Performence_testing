"""TP6 (fiche TP7) — test JDBC dans une base dédiée."""
import csv
import os
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

LAB = Path(__file__).resolve().parent
DC = ["docker", "compose"]


def sql(db, query):
    return subprocess.check_output(
        [*DC, "exec", "-T", "postgres", "sh", "-c",
         'exec psql -XqAt -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$1"', "sh", db],
        text=True, input=query)


def main():
    os.chdir(LAB.parent)
    os.environ["COMPOSE_PROFILES"] = "microservices,tools"
    if not sql("postgres", "SELECT 1 FROM pg_database WHERE datname='db_pool';").strip():
        sql("postgres", "CREATE DATABASE db_pool;")
    ids = sql("db_pool", (LAB/"tp6.sql").read_text()).splitlines()
    if len(ids) != 10000 or not all(x.isdigit() for x in ids):
        sys.exit("Jeu de données incomplet. Vérifier db_pool.")
    out = Path("results") / datetime.now(timezone.utc).strftime("tp6-db-%Y%m%dT%H%M%S%fZ")
    folder = LAB/out
    folder.mkdir(parents=True)
    (folder/"ids.csv").write_text("\n".join(ids)+"\n")
    plan = Path("plans/db_perf_test.jmx")
    print("TP6 | PostgreSQL | 100 utilisateurs en 60 s | 30 min au total | 70/20/10", flush=True)
    run = subprocess.run([*DC, "run", "--rm", "-T", "--user", f"{os.getuid()}:{os.getgid()}",
                          "jmeter", "-n", "-t", str(plan), f"-Jids=/lab/{out}/ids.csv",
                          "-l", str(out/"results.jtl"), "-j", str(out/"jmeter.log"),
                          "-e", "-o", str(out/"reports")])
    counts = Counter()
    errors = elapsed = peak = 0
    if (folder/"results.jtl").exists():
        with (folder/"results.jtl").open(encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                counts[row["label"]] += 1
                errors += row["success"] != "true"
                elapsed += int(row["elapsed"])
                peak = max(peak, int(row["allThreads"]))
    total = sum(counts.values())
    archive = folder.with_suffix(".zip")
    with ZipFile(archive, "x", ZIP_DEFLATED) as z:
        for path in [LAB/plan, LAB/"tp6.sql", folder/"ids.csv", folder/"results.jtl",
                     folder/"reports/statistics.json"]:
            if path.is_file():
                z.write(path, path.name)
    print("ZIP :", archive)
    if total:
        print(f"{total} requêtes | {errors} erreurs | {elapsed/total:.2f} ms en moyenne | pic {peak}")
        for label, n in counts.items():
            print(f"{label} : {n} ({n/total:.1%})")
    if run.returncode or errors or peak < 100 or len(counts) != 3:
        sys.exit(f"Résultats à vérifier. Voir {folder}/jmeter.log")
    print("HTML :", folder/"reports/index.html")


if __name__ == "__main__":
    main()
