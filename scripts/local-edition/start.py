#!/usr/bin/env python3
"""Open the bundled Heart Explorer in a browser, using only Python stdlib."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import webbrowser

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "site"

class LocalHandler(SimpleHTTPRequestHandler):
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".js": "text/javascript", ".mjs": "text/javascript",
        ".json": "application/json", ".wasm": "application/wasm",
        ".gz": "application/octet-stream", ".webp": "image/webp",
        ".mp4": "video/mp4", ".svg": "image/svg+xml",
    }

    def list_directory(self, path):
        self.send_error(403, "Directory listing is disabled")
        return None

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=0, help="Local port (default: automatically choose a free port)")
    parser.add_argument("--no-open", action="store_true", help="Do not launch a browser")
    args = parser.parse_args()
    if not (SITE / "index.html").is_file():
        parser.error("The site folder is missing. Extract the entire ZIP, not just this script.")
    handler = partial(LocalHandler, directory=str(SITE))
    with ThreadingHTTPServer(("127.0.0.1", args.port), handler) as server:
        url = f"http://127.0.0.1:{server.server_address[1]}/"
        print("Heart Explorer is running at " + url, flush=True)
        print("Keep this window open. Press Ctrl+C to stop.", flush=True)
        if not args.no_open:
            try:
                webbrowser.open(url)
            except Exception:
                print("Open the address above in your browser.")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nHeart Explorer stopped.")

if __name__ == "__main__":
    main()
