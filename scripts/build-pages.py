#!/usr/bin/env python3
"""Stage a bounded, rights-cleared static Heart Explorer mirror for GitHub Pages.

The original public source and scientific asset bytes are not modified. This
build deliberately omits unlicensed payloads and may omit optional large banks.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
from pathlib import Path
import re
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 750 * 1024**2
SPEC = importlib.util.spec_from_file_location("heart_asset_restore", ROOT / "scripts/fetch-assets.py")
restore = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(restore)
DONOR_MANIFESTS = [
    "assets/manifest.json",
    "assets/donors/s-20-29/manifest.json",
    "assets/donors/s-20-28/manifest.json",
]


def total_bytes(directory):
    return sum(p.stat().st_size for p in directory.rglob("*") if p.is_file())


def destinations(entry):
    path = entry["path"]
    url = entry["url"].lstrip("/")
    # The original Worker exposes some files at /api/... rather than /assets/...
    # Both are local static routes in this build. No cross-origin runtime calls.
    result = {url}
    if path.startswith("public/"):
        result.add(path.removeprefix("public/"))
    return sorted(result)


def priority(entry):
    p = entry["path"]
    if p.startswith("data/display-compact-v29/mesh/"):
        return (4, "compact-ultra-surface")
    if p.startswith("data/display-compact-v29/cleanup/"):
        return (1, "compact-cleanup")
    if not p.startswith("public/assets/") or entry["group"] != "runtime":
        return None
    parts = p.split("/")
    family = parts[2]
    if family == "donors" and len(parts) > 4:
        family = "/".join(parts[2:5])
    if any(s in family for s in ("clinical", "cmac", "slicerheart")):
        return None
    if any(s in family for s in ("cleanup", "anatomy", "reviewed-mask", "lumen")):
        rank = 0
    elif any(s in family for s in ("probe-heart", "probe-context", "echo-media", "echo-textures", "tee-atlas", "tte-atlas")):
        rank = 1
    elif "fine-surface-v19" in family or "coronary" in family:
        rank = 2
    elif "volume" in family or "display-compact" in family:
        rank = 3
    elif any(s in family for s in ("native", "motion", "fine-surface-v23")):
        rank = 7
    else:
        rank = 5
    return (rank, family)


def required_display_entries(inventory):
    by_path = {e["path"]: e for e in inventory["assets"] if e["redistribution"] == "permitted"}
    required = {}
    for relative in DONOR_MANIFESTS:
        manifest = json.loads((ROOT / "public" / relative).read_text())
        for level in manifest["levels"].values():
            for part in [*level["parts"], *level.get("originalParts", [])]:
                path = "public/" + part["url"].removeprefix("./")
                entry = by_path.get(path)
                if not entry or entry["bytes"] != part["bytes"] or entry["sha256"] != part["sha256"]:
                    raise ValueError("Display volume is missing from the approved exact-byte inventory: " + path)
                required[path] = entry
    return list(required.values())


def stage_group(name, entries, out, base, remaining, *, required=False):
    # Budget conservatively: existing identical files are counted again here.
    estimate = sum(e["bytes"] * len(destinations(e)) for e in entries)
    if estimate > remaining or any(e["bytes"] > 95 * 1024**2 for e in entries):
        if required:
            raise ValueError("Required display volumes exceed the mirror budget")
        return {"group": name, "status": "omitted-budget", "bytes": estimate, "count": len(entries)}
    if not required and len(entries) > 400:
        return {"group": name, "status": "omitted-many-objects", "bytes": estimate, "count": len(entries)}
    print(f"Restoring {name}: {len(entries)} objects, at most {estimate:,} bytes", flush=True)
    with tempfile.TemporaryDirectory(prefix="heart-pages-assets-") as tmp:
        scratch = Path(tmp)
        def get(entry):
            original = ROOT / entry["path"]
            if original.exists():
                # Do not silently replace a newer or divergent tracked object.
                if not restore.file_matches(original, entry):
                    return {"status": "failed", "path": entry["path"], "error": "tracked file differs from inventory"}
                target = restore.checked_path(scratch, entry["path"], create_parents=True)
                shutil.copyfile(original, target)
                return {"status": "verified", "path": entry["path"]}
            return restore.restore_asset(scratch, entry, base, attempts=2, timeout=30)
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(get, entries))
        failures = [r for r in results if r["status"] not in ("verified", "downloaded")]
        if failures:
            for r in failures[:8]:
                print(f"Missing {r['path']}: {r.get('error', r['status'])}", flush=True)
            if required:
                raise ValueError(f"{len(failures)} required display assets failed integrity or transfer")
            return {"group": name, "status": "omitted-unavailable", "bytes": estimate,
                    "count": len(entries), "failed": len(failures)}
        # No partial optional bank is copied after a failed transfer.
        for entry in entries:
            for route in destinations(entry):
                target = out / restore.relative_path(route)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(scratch / entry["path"], target)
        return {"group": name, "status": "included", "bytes": estimate, "count": len(entries)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "_pages")
    parser.add_argument("--base-path", default="/human-heart-scan-explorer")
    parser.add_argument("--budget-mib", type=int, default=650)
    args = parser.parse_args()
    if not 150 <= args.budget_mib <= 750:
        parser.error("Budget must be 150–750 MiB")
    prefix = args.base_path.rstrip("/")
    if prefix and not re.fullmatch(r"/[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*", prefix):
        parser.error("Invalid Pages base path")
    out = args.out.resolve()
    if out.exists():
        raise ValueError("Choose a new output directory (refusing to delete existing data): " + str(out))
    inventory = restore.load_manifest(ROOT / restore.DEFAULT_MANIFEST)
    base = restore.base_url(inventory["assetBaseUrl"])
    permitted = [e for e in inventory["assets"] if e["redistribution"] == "permitted"]
    if any(p.is_symlink() for p in (ROOT / "public").rglob("*")):
        raise ValueError("Refusing public source symlinks")
    shutil.copytree(ROOT / "public", out)
    # The source distribution retains restricted-source adapters/metadata, but
    # any payload marked excluded in the release inventory must never be served.
    for entry in inventory["assets"]:
        if entry["redistribution"] == "excluded" and entry["path"].startswith("public/"):
            excluded = out / entry["path"].removeprefix("public/")
            if excluded.is_file():
                excluded.unlink()
    shutil.copyfile(ROOT / "page.html", out / "index.html")
    for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
        shutil.copyfile(ROOT / name, out / name)
    (out / ".nojekyll").touch()
    budget = min(LIMIT, args.budget_mib * 1024**2)
    core = required_display_entries(inventory)
    required_paths = {e["path"] for e in core}
    report = [stage_group("three donor display volumes", core, out, base, budget-total_bytes(out), required=True)]
    groups = defaultdict(list)
    for entry in permitted:
        if entry["path"] in required_paths:
            continue
        # Existing source files have their own version and remain untouched.
        if entry["path"].startswith("public/") and (ROOT / entry["path"]).is_file():
            continue
        key = priority(entry)
        if key is not None:
            groups[key].append(entry)
    for (_, name), entries in sorted(groups.items()):
        report.append(stage_group(name, entries, out, base, budget-total_bytes(out)))
    # Modify only copies of source routing configuration. Scientific payloads
    # downloaded above are not rewritten, decoded, or otherwise transformed.
    source_files = [ROOT / "page.html", *[p for p in (ROOT / "public").rglob("*")
                    if p.is_file() and p.suffix in (".js", ".mjs", ".json", ".html", ".css")]]
    root_url = re.compile(r'''(["'\x60])/(api|assets)/''')
    for source in source_files:
        target = out / ("index.html" if source == ROOT / "page.html" else source.relative_to(ROOT / "public"))
        if not target.is_file():
            continue
        original = target.read_text(encoding="utf-8")
        rewritten = root_url.sub(lambda match: match[1]+prefix+"/"+match[2]+"/", original)
        if source == ROOT / "page.html":
            link = '<a class="project-link" href="./mirror-status.html">GitHub Pages mirror &amp; asset availability</a>\n      '
            rewritten = rewritten.replace('<a class="project-link project-link-source"', link+'<a class="project-link project-link-source"', 1)
        if rewritten != original:
            target.write_text(rewritten, encoding="utf-8")
    # Omitted fine-data banks are not silently substituted with other scans.
    # The source app retains its existing unavailable states and resident preview.
    status = {"schemaVersion": 1, "profile": "bounded-public-pages",
              "source": "public Heart Explorer source", "originalSite": base,
              "basePath": prefix, "includedAndOmittedGroups": report,
              "limitations": ["This is a reduced, independent mirror of the public source.",
                              "Clinical examples with unresolved redistribution rights are not included.",
                              "Optional fine-volume, native and prepared-section banks may be absent.",
                              "Restored scientific payloads retain their exact approved bytes."]}
    (out / "mirror-status.json").write_text(json.dumps(status, indent=2)+"\n")
    import html
    rows = "".join("<tr><td>"+html.escape(r["group"])+"</td><td>"+html.escape(r["status"])+"</td></tr>" for r in report)
    (out / "mirror-status.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>Heart Explorer mirror status</title><style>body{font:16px system-ui;max-width:850px;margin:48px auto;padding:0 20px;line-height:1.6}td,th{padding:6px 12px;text-align:left;border-bottom:1px solid #ddd}a{color:#1464ad}</style>'
        '<h1>Heart Explorer — GitHub Pages mirror</h1><p>This independently hosted public-source mirror prioritizes the three measured display volumes. '
        'Optional high-resolution banks and clinical examples may be absent; unavailable data are not replaced with synthetic or alternate scans. '
        'This educational viewer is not for clinical diagnosis or procedural planning.</p>'
        '<p><a href="./">Open the mirror</a> · <a href="'+html.escape(base)+'">Original Heart Explorer</a> · '
        '<a href="./THIRD_PARTY_NOTICES.md">Data credits and licenses</a> · <a href="./mirror-status.json">Build inventory</a></p>'
        '<table><thead><tr><th>Asset family</th><th>Status</th></tr></thead><tbody>'+rows+'</tbody></table></html>', encoding="utf-8")
    size = total_bytes(out)
    if size > budget:
        raise ValueError(f"Final site size {size:,} exceeds the {budget:,}-byte budget")
    for relative in DONOR_MANIFESTS:
        manifest = json.loads((out / relative).read_text())
        for level in manifest["levels"].values():
            for part in [*level["parts"], *level.get("originalParts", [])]:
                p = out / part["url"].removeprefix("./")
                if not restore.file_matches(p, part):
                    raise ValueError("Final display volume verification failed: "+str(p))
    print(f"Staged {size:,} bytes at {out}", flush=True)


if __name__ == "__main__":
    main()
