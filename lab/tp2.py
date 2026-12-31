"""Run TP2 from WSL using only Docker Compose and Python's standard library."""
import csv
import datetime
import math
import os
from pathlib import Path
import statistics
import subprocess
import sys
import threading
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

from tp1 import STATS_FORMAT, DC, ROOT, monitor, output

PLAN = ROOT / "lab/plans/tp2.jmx"
PM = [*DC, "--profile", "perfmon"]


def configure(folder, agent):
    tree = ET.parse(PLAN)
    metrics = tree.find(".//*[@testname='PerfMon Metrics Collector']")
    metrics.set("enabled", str(agent).lower())
    metrics.find("stringProp[@name='filename']").text = "/lab/" + str(folder/"perfmon.csv")
    tree.write(folder/"tp2.jmx", encoding="utf-8", xml_declaration=True)
    schedule = tree.find(".//collectionProp[@name='Schedule']")
    phases = [tuple(int(v.text) for v in row) for row in schedule]
    def prop(key):
        return tree.find(f".//stringProp[@name='{key}']").text
    config = [
        "TP2 | Configuration JMeter",
        f"GET {prop('HTTPSampler.domain')}:{prop('HTTPSampler.port')}{prop('HTTPSampler.path')}?keyword=",
        "Free-Form Arrivals | arrivées par minute",
        *(f"  {a:3} -> {b:3} pendant {minutes} min" for a,b,minutes in phases),
        f"AutoStop : erreurs > {prop('error_rate')} % pendant {prop('error_rate_length')} s",
        "Mesures : Docker stats" + (" et PerfMon Linux" if agent else " (agent indisponible)")
    ]
    return "\n".join(config)


def package(folder, config, code):
    jtl = folder/"requests.jtl"
    rows = []
    if jtl.exists():
        with jtl.open(encoding="utf-8-sig") as f:
            rows = [r for r in csv.DictReader(f) if r["label"] == "Catalogue disponible"]
    if not rows:
        sys.exit(f"Aucune requête enregistrée. Aucun ZIP créé. Consulter lab/{folder}/jmeter.log")
    times = sorted(int(r["elapsed"]) for r in rows)
    start = min(int(r["timeStamp"]) for r in rows)
    end = max(int(r["timeStamp"])+int(r["elapsed"]) for r in rows)
    seconds = (end-start)/1000
    n = len(rows)
    errors = sum(r["success"]!="true" for r in rows)
    result = [
        "TP2 | Résultats JMeter",
        f"Durée mesurée : {seconds:.1f} s   Requêtes : {n}",
        f"Erreurs : {errors} ({100*errors/n:.2f} %)   Débit : {n/max(seconds,.001):.2f} req/s",
        f"Moyenne : {statistics.mean(times):.2f} ms   P95 : {times[math.ceil(.95*n)-1]} ms   Max : {times[-1]} ms",
    ]
    if code or seconds < 535:
        result.append("Exécution interrompue ou écourtée. Vérifier le journal.")
    for name in ("resources.csv","perfmon.csv"):
        path=folder/name
        if not path.exists() or len(path.read_bytes().splitlines()) < 2:
            result.append("Mesures absentes : "+name)
    report = config+"\n\n"+"\n".join(result)
    print("\n"+report)
    (folder/"synthese.txt").write_text(report+"\n",encoding="utf-8")
    archive = folder.with_suffix(".zip")
    with ZipFile(archive,"x",ZIP_DEFLATED) as z:
        for p in folder.iterdir():
            if p.suffix in (".jmx",".csv",".jtl",".txt"):
                z.write(p,p.name)
    print("ZIP :",ROOT/"lab"/archive)
    return code or int(bool(errors))


def main():
    subprocess.run([*DC,"exec","-T","product-service","curl","-fsS","-o","/dev/null",
                    "http://localhost:8082/api/v1/products/search?keyword="],check=True)
    ids=output(*DC,"ps","-q","product-service","postgres").split()
    if len(ids)!=2:
        sys.exit("Vérifier product-service et postgres avec docker compose ps.")
    agent=subprocess.run([*PM,"up","-d","--build","perfmon"]).returncode==0
    folder=Path("results")/datetime.datetime.now(datetime.timezone.utc).strftime("tp2-%Y%m%dT%H%M%S%fZ")
    (ROOT/"lab"/folder).mkdir(parents=True)
    os.chdir(ROOT/"lab")
    # JMeter runs in /lab. Docker Compose still resolves the project at the repo root.
    config=configure(folder,agent)
    print(config,flush=True)
    proc=subprocess.Popen(["docker","stats","--format",STATS_FORMAT,*ids],
                          stdout=subprocess.PIPE,text=True)
    worker=threading.Thread(target=monitor,args=(proc,folder/"resources.csv"))
    worker.start()
    try:
        code=subprocess.run([*DC,"run","--rm","-T","--user",f"{os.getuid()}:{os.getgid()}",
                             "jmeter","-n","-t",str(folder/"tp2.jmx"),"-l",str(folder/"requests.jtl"),
                             "-j",str(folder/"jmeter.log")],cwd=ROOT).returncode
    finally:
        proc.terminate()
        proc.wait()
        worker.join()
    return package(folder,config,code)


if __name__=="__main__":
    sys.exit(main())
