"""TP5 — replay the BlazeMeter recording once against Atelier in Docker."""
import csv
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

LAB = Path(__file__).resolve().parent
PLAN = Path('plans/TP5_Atelier_Shopping.jmx')
T = 500  # ms, target for each recorded HTTP sampler


def summarize(rows):
    if not rows:
        return False
    ok = [int(r['elapsed']) for r in rows if r['success'] == 'true']
    for r in rows:
        print(f"{r['label']} | {r['responseCode']} | {r['elapsed']} ms | {r['success']} {r.get('failureMessage', '')}")
    print(f"{len(rows)}/13 requêtes | {len(rows)-len(ok)} erreur(s)")
    if len(rows) != 13 or any(not r['label'].startswith(f'{i:02} ') for i, r in enumerate(rows, 1)):
        print("Parcours incomplet. Vérifier la dernière étape et le panier avant de relancer.")
        return False
    satisfied = sum(v <= T for v in ok)
    tolerated = sum(T < v <= 4*T for v in ok)
    print(f"APDEX HTTP (T = {T} ms) : {(satisfied + tolerated/2)/len(rows):.3f}")
    print(f"Satisfaisantes : {satisfied} | Tolérables : {tolerated} | Frustrantes : {len(rows)-satisfied-tolerated}")
    return len(ok) == len(rows)


def main():
    os.chdir(LAB.parent)
    os.environ['COMPOSE_PROFILES'] = 'microservices,tools'
    out = Path('results') / datetime.now(timezone.utc).strftime('tp5-ui-%Y%m%dT%H%M%S%fZ')
    folder = LAB/out
    folder.mkdir(parents=True)
    print("TP5 | Atelier | 1 utilisateur, 1 parcours | Panier vide requis", flush=True)
    run = subprocess.run(['docker','compose','run','--rm','-T','--user',f'{os.getuid()}:{os.getgid()}',
                          'jmeter','-n','-t',str(PLAN),'-l',str(out/'results.jtl'),'-j',str(out/'jmeter.log'),
                          '-Jjmeter.save.saveservice.subresults=false',
                          f'-Jjmeter.reportgenerator.apdex_satisfied_threshold={T}',
                          f'-Jjmeter.reportgenerator.apdex_tolerated_threshold={4*T}',
                          '-e','-o',str(out/'html')])
    jtl = folder/'results.jtl'
    if not jtl.exists():
        sys.exit(f"Aucun résultat. Voir {folder}/jmeter.log")
    with jtl.open(encoding='utf-8-sig', newline='') as f:
        passed = summarize(list(csv.DictReader(f)))
    archive = folder.with_suffix('.zip')
    with ZipFile(archive, 'x', ZIP_DEFLATED) as z:
        for file in (LAB/PLAN, jtl, folder/'html/statistics.json'):
            if file.is_file():
                z.write(file, file.name)
    print('ZIP :', archive)
    if run.returncode or not passed:
        sys.exit(f"Vérifier les résultats et {folder}/jmeter.log")
    print('Parcours réussi. Panier final vide.')


if __name__ == '__main__':
    main()
