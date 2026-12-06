# Heart Explorer — Local Edition

1. Extract the **entire** ZIP into a normal folder (do not run files inside the archive).
2. Install Python 3.9 or newer if it is not already available: https://www.python.org/downloads/
3. macOS: double-click Start Heart Explorer.command, or open Terminal in this folder and run `python3 start.py`.
   Windows: double-click Start Heart Explorer.bat, or run `py -3 start.py`.
   Linux: run `python3 start.py`.
4. A browser should open automatically. If not, copy the localhost URL printed by the launcher. Keep that terminal window open; Ctrl+C stops the server.

The application entrypoint is site/index.html, but opening it as file:// is not supported. The launcher serves files only to 127.0.0.1 and sends opaque gzip bytes unchanged. It needs no cloud credentials, Node.js, or internet connection to render the bundled scans.

## Included and omitted

The three measured HOA donor volumes (clean and original, low and high detail) are required and verified at package build. Selected optional permitted assets are included subject to availability and size; see site/mirror-status.html (or the in-app asset availability link). The default startup uses the fast measured volume; choose Base Volume Detail manually for higher detail. The orthogonal cuts and probe reformats use the resident volume. Ultra section and fine-volume banks are not included in this bounded edition; automatic downloads and automatic high-detail surface upgrades are disabled. The user can request prepared surfaces where the required assets are present. Some optional cleanup meshes, native studies, echo reference media, and clinical data are absent. Links to external publications and externally hosted reference media require the internet.

The preserved specimens are educational and not for clinical diagnosis or procedure planning. Review site/THIRD_PARTY_NOTICES.md and source citations. Original source and additional asset setup: https://github.com/o-zhu/human-heart-scan-explorer

## Troubleshooting

- If macOS blocks the command file or it has no execute permission, use Terminal and run `python3 start.py` in the extracted folder.
- If Python cannot be found, install Python 3.9+.
- If the browser does not open, copy the loopback URL shown in the terminal.
- If rendering is slow, use Fast base volume detail, a supported browser, and hardware-accelerated WebGL.
- Do not expose the launcher to the internet. It is a local development/educational server.
