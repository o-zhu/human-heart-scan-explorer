# Local Edition: one download, offline use

[**Download the Local Edition ZIP**](https://github.com/o-zhu/human-heart-scan-explorer/releases/tag/local-edition-v89.1). Download the asset named `Heart-Explorer-Local.zip`, not GitHub's automatically generated source-code ZIP. The release includes a SHA-256 sidecar for optional archive verification.

After extracting the entire archive, use the macOS or Windows launcher or run `python3 start.py` (Windows: `py -3 start.py`). Python 3.9+ and a modern browser are the only prerequisites. The launcher opens the bundled `site/index.html` through a server bound to 127.0.0.1, not a public network interface. The application uses browser workers and same-origin binary fetches; opening the HTML file directly is unsupported. See the included README for troubleshooting.

## What is included?

This edition restores exact, verified, redistribution-permitted assets within a 650 MiB staging budget. The three low- and high-resolution cleaned and original HOA display volumes are mandatory; optional compatible families are included only when their exact bytes are available. The package preserves attribution and the source's exclusion decisions. The status page and JSON inventory identify included and omitted families. Automatic high-detail and fine bank requests are disabled in the generated local runtime, with resident-volume cutaways and a fast startup. Users can choose high base volume detail manually. Optional prepared surfaces may depend on unavailable cleanup assets. Independent external echo references need connectivity. This is not a guarantee of every live hosted feature or original 19.85 µm acquisition.

## Build it yourself

Clone or download the public source and run from the repository root:

```sh
python3 scripts/build-local.py --out Heart-Explorer-Local --zip Heart-Explorer-Local.zip
```

The build needs internet access to retrieve checksum-verified assets, and enough free disk space for the staged folder and archive. It does not overwrite existing output. After building, the local launcher works without network access for included assets.

## Larger research/developer installation

For additional approved banks, use the original source checkout rather than the bounded local ZIP:

```sh
python3 scripts/fetch-assets.py --list
python3 scripts/fetch-assets.py --group all --report asset-restore-report.json
python3 scripts/serve-local.py
```

The first command reports the exact licensed inventory and expected download size. The second restores runtime and fine-data assets, reuses already verified files, checks every SHA-256 digest, and reports missing or failed assets. It may require substantial disk space and some assets may no longer be available from the original host. It never downloads excluded datasets. Review the report before interpreting missing or partial features. The original server exposes the supported local scan/API paths on localhost. See [asset setup and rights](assets.md), [deployment requirements](deployment.md), and [scientific limitations](methods.md).

The ZIP is generated and published by [the local-release workflow](https://github.com/o-zhu/human-heart-scan-explorer/actions/workflows/local-release.yml), separate from the existing Pages and ChatGPT deployments. It never copies private reconstruction workspace data or restricted clinical payloads.
