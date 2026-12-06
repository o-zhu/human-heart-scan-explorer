# GitHub Pages mirror

The existing ChatGPT-hosted website and private reconstruction workspace are unchanged. This deployment uses the **public source** and the approved asset inventory, not a snapshot of the private reconstruction workspace or a complete copy of the existing hosted storage.

## Enable the mirror

1. Open [Settings → Pages](https://github.com/o-zhu/human-heart-scan-explorer/settings/pages).
2. Set **Build and deployment → Source** to **GitHub Actions**.
3. Open [Actions → Heart Explorer Pages mirror](https://github.com/o-zhu/human-heart-scan-explorer/actions/workflows/pages.yml), select **Run workflow** on main. Alternatively re-run a previous successful build's failed deploy job if its artifact is still available.
4. Once deployment succeeds, open https://o-zhu.github.io/human-heart-scan-explorer/. Check the in-app mirror-status link for the exact included and omitted asset families.

The workflow first restores the exact approved display volumes for all three public HOA donors, then adds whole optional asset families within a conservative 650 MiB budget. It mirrors approved immutable objects from the original public host at build time using the existing hash-verified downloader. Runtime assets are served from GitHub Pages itself. No credentials, restricted clinical recordings, or private workspace objects are copied. A failed required asset transfer stops the build; failed optional families remain omitted. The artifact includes a human-readable and machine-readable inventory.

The build preserves the original public source and uses a separate output directory. It relocates root-relative API and asset paths in deployment-only source configuration to the repository's Pages subpath. The app's original error and fallback behavior remains in place. Full arbitrary-plane fine banks, some optional native/motion data, and unrestricted clinical examples cannot be assumed available. Check the published URL for browser rendering, gzip handling, MIME types, and correct behavior; a successful artifact build alone is not a browser validation.

## Local build

From the repository root, run:

```sh
python scripts/build-pages.py --base-path /human-heart-scan-explorer
```

This creates `_pages/` and needs network access and the original public asset host to supply the precise approved payloads. The script refuses to overwrite an existing output directory. For a local root-path preview use `--base-path /` and serve the resulting folder over localhost. The original framework hosting workflow and existing local server are unchanged.

GitHub Pages has a published-site limit of 1 GB and a soft bandwidth limit of 100 GB/month; this is deliberately not a general-purpose high-resolution data CDN. For the full-resolution independent deployment, place licensed, verified large banks on a separate appropriate object host and validate CORS, byte delivery, and licensing before enabling them.
