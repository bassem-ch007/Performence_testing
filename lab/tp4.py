"""Workshop TP4 (handout TP5). Run the read-only endurance plan from WSL."""
import csv
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
PLAN = Path("plans/endurance_test_plan.jmx")
DC = ["docker", "compose"]


def collect(folder):
    jtl = folder / "resultats_endurance.jtl"
    if not jtl.exists():
        sys.exit(f"Aucun résultat. Voir {folder}/jmeter.log")
    with jtl.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        sys.exit(f"Journal vide. Voir {folder}/jmeter.log")
    start = min(int(r["timeStamp"]) for r in rows)
    end = max(int(r["timeStamp"]) + int(r["elapsed"]) for r in rows)
    errors = sum(r["success"] != "true" for r in rows)
    peak = max(int(r["allThreads"]) for r in rows)
    print(f"Requêtes : {len(rows)} | Erreurs : {errors} ({errors/len(rows):.2%}) | Pic : {peak} utilisateurs")
    print(f"Intervalle mesuré : {(end-start)/1000:.1f} s | Temps moyen : {sum(int(r['elapsed']) for r in rows)/len(rows):.2f} ms")
    if end-start < 590000 or peak < 50:
        print("Charge ou durée inférieure au profil prévu. Vérifier le journal.")
    archive = folder.with_suffix(".zip")
    with ZipFile(archive, "x", ZIP_DEFLATED) as z:
        z.write(ROOT/"lab"/PLAN, PLAN.name)
        for name in (jtl.name, "jmeter.log", "rapport_endurance_html/statistics.json"):
            if (folder/name).is_file():
                z.write(folder/name, Path(name).name)
    print("ZIP :", archive)
    html = folder/"rapport_endurance_html/index.html"
    if html.exists():
        print("HTML :", html)


def main():
    os.chdir(ROOT)
    os.environ["COMPOSE_PROFILES"] = "microservices"
    url = "http://localhost:8082/api/v1/products/search?keyword=Halo"
    data = subprocess.check_output([*DC,"exec","-T","product-service","curl","-fsS","--max-time","10",url])
    if not json.loads(data):
        sys.exit("Recherche Halo vide. Lancer bash lab/run seed avant le test.")
    out = Path("results") / datetime.datetime.now(datetime.timezone.utc).strftime("tp4-endurance-%Y%m%dT%H%M%S%fZ")
    folder = ROOT/"lab"/out
    folder.mkdir(parents=True)
    print("TP4 | 50 utilisateurs en 60 s | Durée totale : 600 s | Pause moyenne : 2 s",flush=True)
    run = subprocess.run([*DC, "run", "--rm", "-T", "--user", f"{os.getuid()}:{os.getgid()}",
                          "jmeter", "-n", "-t", str(PLAN), "-l", str(out/"resultats_endurance.jtl"),
                          "-j", str(out/"jmeter.log"), "-e", "-o", str(out/"rapport_endurance_html"),
                          "-Jjmeter.reportgenerator.overall_granularity=10000"])
    collect(folder)
    return run.returncode


if __name__ == "__main__":
    sys.exit(main())
