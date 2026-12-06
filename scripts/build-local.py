#!/usr/bin/env python3
"""Build and optionally zip a portable, rights-cleared offline Heart Explorer edition."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "scripts" / "local-edition"

def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Local runtime patch no longer matches exactly: "+old[:90])
    return source.replace(old, new, 1)

def configure_local_runtime(site):
    # Only the generated copy is modified. The hosted/public source stays intact.
    app = site / "app.js"
    source = app.read_text(encoding="utf-8")
    source = replace_once(source, "const ultraVolume=donor.kind==='clinical'?null:new UltraVolumeSource({manifestUrl:donor.ultraVolumeManifestUrl,cacheName:donor.volumeCacheName,activity:scanActivity});",
        "const ultraVolume=null; // Offline edition uses resident measured volumes.")
    source = replace_once(source, "ultraFailed=false,cutFaceQuality='ultra';",
        "ultraFailed=false,cutFaceQuality='detail';")
    source = replace_once(source, "cutFaceQuality=v.cutFaceQuality==='detail'?'detail':'ultra';",
        "cutFaceQuality='detail'; // Fine orthogonal bank is not packaged.")
    source = replace_once(source, "initialVolumeThreshold:manifest?.defaultThreshold??.32,onSurfaceChoice:cancelCoronaryRestore",
        "initialVolumeThreshold:manifest?.defaultThreshold??.32,onSurfaceChoice:cancelCoronaryRestore,autoStart:false")
    source = replace_once(source, " void sectionDetail.init().then(async()=>{\n  await prepareUltra();updateUltraFocus();queueDetailedSections();\n  for(const[i,a]of ['X','Y','Z'].entries())$('sliceRange'+a).step=1/(sectionCount(i)-1);\n }).catch(error=>{setText('capDetailStatus','Volume texture · detailed sections unavailable');console.warn(error);});",
        " setText('capDetailStatus','Resident measured volume · offline edition');\n const quality=$('cutFaceQuality');if(quality){quality.querySelector('[value=\"detail\"]').textContent='Resident measured volume';quality.querySelector('[value=\"ultra\"]').disabled=true;quality.disabled=true;}\n const download=$('scanDownloadBar');if(download){download.hidden=true;download.style.display='none';}\n")
    source = replace_once(source, "const target=restoredLevel||manifest.defaultLevel||Object.keys(manifest.levels)[0];",
        "const target=restoredLevel||manifest.previewLevel||'low';")
    # Prevent explicit retry of a nonexistent orthogonal section collection.
    source = replace_once(source, "async function prepareUltra(){",
        "async function prepareUltra(){\n throw new Error('Ultra section bank is not included in this offline edition.');")
    app.write_text(source, encoding="utf-8")
    status_path = site / "mirror-status.json"
    status = json.loads(status_path.read_text())
    status["profile"] = "bounded-offline-local"
    status["limitations"].extend([
        "This offline edition starts with the fast measured volume; select high detail manually.",
        "Fine-volume and orthogonal section banks are not included. Cuts use resident measured volumes.",
        "Automatic surface upgrades and background section downloads are disabled."
    ])
    status_path.write_text(json.dumps(status, indent=2)+"\n",encoding="utf-8")
    html_path = site / "mirror-status.html"
    html = html_path.read_text(encoding="utf-8")
    html = html.replace("GitHub Pages mirror", "Local Edition").replace("GitHub Pages mirror &amp; asset availability", "Local Edition &amp; asset availability")
    html = html.replace("<table>", "<p><strong>Offline mode:</strong> fine-volume and orthogonal section banks are not included; cutaways use the resident measured volume. Choose high base volume detail manually. Automatic surface upgrades are disabled.</p><table>", 1)
    html_path.write_text(html, encoding="utf-8")
    page = site / "index.html"
    page.write_text(page.read_text(encoding="utf-8").replace("GitHub Pages mirror &amp; asset availability","Local Edition &amp; asset availability"), encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=ROOT / "Heart-Explorer-Local")
    p.add_argument("--zip", type=Path, help="Optional ZIP output (and SHA-256 sidecar)")
    p.add_argument("--budget-mib", type=int, default=650)
    args = p.parse_args()
    out = args.out.resolve()
    if out.exists():
        p.error("Output folder already exists; choose a new path")
    if args.zip and args.zip.resolve().exists():
        p.error("ZIP output already exists; choose a new path")
    if args.zip and args.zip.resolve().is_relative_to(out):
        p.error("ZIP output must be outside the bundle folder")
    out.mkdir(parents=True)
    subprocess.run([sys.executable, str(ROOT/"scripts/build-pages.py"),
                    "--out", str(out/"site"), "--base-path", "/",
                    "--budget-mib", str(args.budget_mib)], check=True)
    configure_local_runtime(out/"site")
    for filename in ("start.py", "Start Heart Explorer.command", "Start Heart Explorer.bat", "README.txt"):
        shutil.copy2(TEMPLATES/filename, out/filename)
    (out/"Start Heart Explorer.command").chmod(0o755)
    if args.zip:
        zip_path = args.zip.resolve()
        zip_path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zip_path, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as z:
            for file in sorted(out.rglob("*")):
                if file.is_file():
                    z.write(file, "Heart-Explorer-Local/"+file.relative_to(out).as_posix())
        digest = hashlib.sha256()
        with zip_path.open("rb") as stream:
            for chunk in iter(lambda:stream.read(1024*1024), b""):
                digest.update(chunk)
        zip_path.with_name(zip_path.name+".sha256").write_text(digest.hexdigest()+"  "+zip_path.name+"\n")
        print(f"Created {zip_path}: {zip_path.stat().st_size:,} bytes", flush=True)
    print("Local edition: "+str(out), flush=True)

if __name__ == "__main__":
    main()
