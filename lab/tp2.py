"""Open TP2 in Windows JMeter and save a single run folder from WSL."""
import csv
import datetime
import subprocess
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

from tp1_gui import ROOT, prepare, windows

PLAN = ROOT / "lab/plans/tp2.jmx"


def configure(folder):
    tree = ET.parse(PLAN)
    for name, filename in [("Summary Report","requests.jtl"),("PerfMon Metrics Collector","perfmon.csv")]:
        node = tree.find(f".//*[@testname='{name}']/stringProp[@name='filename']")
        node.text = windows(folder/filename)
    path = folder/"tp2.jmx"
    tree.write(path, encoding="utf-8", xml_declaration=True)
    return path


def collect(folder):
    dest = ROOT/"lab/results"/(folder.name+".zip")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with ZipFile(dest, "x", ZIP_DEFLATED) as out:
        out.write(PLAN, PLAN.name)
        for f in folder.iterdir():
            if f.suffix.lower() in (".jtl",".csv",".png",".jpg",".webp"):
                out.write(f, f.name)
    print("Upload:",dest)
    metrics = folder/"perfmon.csv"
    if not metrics.exists() or metrics.stat().st_size < 150:
        print("PerfMon data missing or incomplete. Keep the JMeter results.")
    if (folder/"requests.jtl").exists():
        with (folder/"requests.jtl").open(encoding="utf-8-sig") as f:
            samples=list(csv.DictReader(f))
        print("Requests:",len(samples),"Errors:",sum(s.get("success")!="true" for s in samples))
    else:
        print("No request data. Check jmeter.log in the Windows folder.")


def main():
    base, home = prepare()
    # Test the endpoints from Windows, where JMeter runs.
    check = """
    $ErrorActionPreference = 'Stop'
    $r = Invoke-WebRequest -UseBasicParsing -Uri 'http://localhost:8082/api/v1/products/search?keyword=' -TimeoutSec 10
    if ($r.StatusCode -ne 200) { throw 'Check product-service' }
    if (-not (Get-NetTCPConnection -LocalPort 4444 -State Listen -ErrorAction SilentlyContinue)) {
        throw 'Start the Windows PerfMon agent on TCP 4444 before opening JMeter.'
    }
    """
    if subprocess.run(["powershell.exe","-NoProfile","-Command",check]).returncode:
        sys.exit("Preflight failed. No load was sent.")
    folder = base / datetime.datetime.now(datetime.timezone.utc).strftime("tp2-%Y%m%dT%H%M%S%fZ")
    folder.mkdir()
    path = configure(folder)
    print("Save the PerfMon screenshot here before exiting:",windows(folder),flush=True)
    subprocess.Popen(["explorer.exe",windows(folder)])
    subprocess.run(["java.exe","-Xmx1g","-jar","ApacheJMeter.jar","-Jlanguage=en",
                    "-t",windows(path),"-j",windows(folder/"jmeter.log")],
                   cwd=home/"bin",check=True)
    collect(folder)


if __name__ == "__main__":
    main()
