"""Third workshop assignment. The handout calls it TP4 - Spike Testing."""
import csv
import datetime
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
PLAN = Path("plans/spike_test.jmx")


def collect(folder):
    with (folder/"results.jtl").open(encoding="utf-8-sig") as f:
        rows = csv.DictReader(f)
        total = errors = peak = 0
        for row in rows:
            total += 1
            errors += row["success"] != "true"
            peak = max(peak, int(row["allThreads"]))
    if not total:
        sys.exit(f"No HTTP results. Check {folder}/jmeter.log")
    print(f"Requêtes : {total} | Erreurs : {errors} ({errors/total:.2%}) | Pic observé : {peak} utilisateurs")
    with ZipFile(folder.with_suffix(".zip"),"x",ZIP_DEFLATED) as archive:
        archive.write(ROOT/"lab"/PLAN,PLAN.name)
        for name in ("results.jtl","html/statistics.json","jmeter.log"):
            if (folder/name).exists():
                archive.write(folder/name,Path(name).name)
    print("ZIP :",folder.with_suffix(".zip"))
    if (folder/"html/index.html").exists():
        print("HTML :",folder/"html/index.html")


def main():
    os.chdir(ROOT)
    os.environ["COMPOSE_PROFILES"]="microservices"
    dc=["docker","compose"]
    subprocess.run([*dc,"exec","-T","product-service","curl","-fsS","-o","/dev/null",
                    "http://localhost:8082/api/v1/products"],check=True)
    out=Path("results")/datetime.datetime.now(datetime.timezone.utc).strftime("tp3-spike-%Y%m%dT%H%M%S%fZ")
    folder=ROOT/"lab"/out
    folder.mkdir(parents=True)
    print("10 utilisateurs, puis 500 pendant 30 s, retour à 10. Durée prévue : 130 s.", flush=True)
    run=subprocess.run([*dc,"run","--rm","-T","--user",f"{os.getuid()}:{os.getgid()}",
                        "jmeter","-n","-t",str(PLAN),"-l",str(out/"results.jtl"),
                        "-j",str(out/"jmeter.log"),"-e","-o",str(out/"html"),
                        "-Jjmeter.reportgenerator.overall_granularity=2000"])
    if (folder/"results.jtl").exists():
        collect(folder)
    else:
        sys.exit(f"No JTL. Check {folder}/jmeter.log")
    return run.returncode


if __name__=="__main__":
    sys.exit(main())
