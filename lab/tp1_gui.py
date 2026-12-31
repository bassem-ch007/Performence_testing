"""WSL entry point. Open the Windows GUI without starting the test."""
import csv
import datetime
import json
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

from tp1 import STATS_FORMAT, DC, ROOT, monitor, output, products


def windows(path):
    return output("wslpath", "-w", str(path))


def prepare():
    if not shutil.which("java.exe"):
        sys.exit("Windows Java required. Check java.exe -version in WSL or add the Windows JDK bin to PATH.")
    local = output("powershell.exe", "-NoProfile", "-Command", "$env:LOCALAPPDATA")
    base = Path(output("wslpath", "-u", local)) / "Atelier-JMeter"
    base.mkdir(exist_ok=True)
    home = base / "apache-jmeter-5.6.3"
    if not (home/"bin/ApacheJMeter.jar").is_file():
        # Reuse the distribution from the lab image, including its installed plugins.
        subprocess.run([*DC, "build", "jmeter"], check=True)
        image = output(*DC, "--profile", "tools", "config", "--images", "jmeter")
        cid = output("docker", "create", image)
        try:
            home.mkdir(exist_ok=True)
            subprocess.run(["docker", "cp", cid+":/opt/jmeter/.", str(home)], check=True)
        finally:
            subprocess.run(["docker", "rm", cid], check=True)
    return base, home


def check_api():
    initial = products()
    def read(path):
        raw = output(*DC,"exec","-T","product-service","curl","-fsS",
                     "http://localhost:8082/api/v1/products/"+path)
        return json.loads(raw)
    available = read("search?keyword=")
    expected = {str(p["id"]) for p in initial if p["active"] and p["stockQuantity"] > 0}
    if not expected or expected != {str(p["id"]) for p in available}:
        sys.exit("Availability check failed. Verify the seed and products/search?keyword=.")
    if str(read("1")["id"]) != "1":
        sys.exit("Product 1 is missing.")
    return len(initial), len(available)


def prepare_plan(folder):
    plan = ET.parse(ROOT/"lab/plans/tp1-gui.jmx")
    listener = plan.find(".//ResultCollector[@guiclass='SummaryReport']")
    listener.find("stringProp[@name='filename']").text = windows(folder/"results.jtl")
    path = folder/"tp1-gui.jmx"
    plan.write(path, encoding="utf-8", xml_declaration=True)
    return path


def package(folder):
    archive = ROOT/"lab/results"/(folder.name+".zip")
    archive.parent.mkdir(exist_ok=True)
    with ZipFile(archive,"x",ZIP_DEFLATED) as z:
        for f in folder.iterdir():
            if f.suffix.lower() in (".png",".jpg",".jpeg",".webp",".csv",".json",".jtl"):
                z.write(f,f.name)
        # The portable plan omits the machine-specific Windows output path.
        z.write(ROOT/"lab/plans/tp1-gui.jmx","tp1-gui.jmx")
    print("Upload:",archive)
    if not (folder/"results.jtl").exists():
        sys.exit("No JTL recorded. Check the Summary Report filename and jmeter.log.")
    with (folder/"results.jtl").open(encoding="utf-8-sig") as f:
        rows=list(csv.DictReader(f))
    print("Samples:",len(rows),"/ 300. Errors:",sum(r.get("success")!="true" for r in rows))
    if len(rows)!=300:
        print("Unexpected sample count. Keep this archive for analysis.")


def main():
    base,home=prepare()
    before,available=check_api()
    ids=output(*DC,"ps","-q","product-service","postgres").split()
    if len(ids)!=2:
        sys.exit("Start product-service and postgres first.")
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder=base/("tp1-gui-"+stamp)
    folder.mkdir()
    plan=prepare_plan(folder)
    meta=dict(initial_count=before,available=available,commit=output("git","rev-parse","HEAD"),
              docker=output("docker","info","--format","{{.NCPU}} CPUs / {{.MemTotal}} bytes / {{.ServerVersion}}"),
              compose=output(*DC,"version"))
    print("Save screenshots here before closing JMeter:",windows(folder),flush=True)
    subprocess.Popen(["explorer.exe",windows(folder)])
    proc=subprocess.Popen(["docker","stats","--format",STATS_FORMAT,*ids],
                          stdout=subprocess.PIPE,text=True)
    worker=threading.Thread(target=monitor,args=(proc,folder/"resources.csv"))
    worker.start()
    try:
        subprocess.run(["java.exe","-Xmx1g","-jar","ApacheJMeter.jar","-Jlanguage=en",
                        "-t",windows(plan),"-j",windows(folder/"jmeter.log")],
                       cwd=home/"bin",check=True)
    finally:
        proc.terminate()
        proc.wait()
        worker.join()
        try:
            meta["final_count"]=len(products())
        except (ValueError,subprocess.CalledProcessError):
            print("Final product count unavailable.")
        (folder/"environment.json").write_text(json.dumps(meta,indent=2))
        package(folder)


if __name__=="__main__":
    main()
