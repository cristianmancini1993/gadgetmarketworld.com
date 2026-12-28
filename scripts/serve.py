#!/usr/bin/env python3
"""Server di sviluppo locale per il sito statico gadgetmarketworld.com.

Uso:
    python3 scripts/serve.py            # http://localhost:8000
    python3 scripts/serve.py 8080       # porta custom
    python3 scripts/serve.py --no-open  # non apre il browser

Caratteristiche:
  - serve la root del repo (la cartella che contiene index.html)
  - URL "puliti": /it/fold360 -> /it/fold360/index.html, /it/about-us -> about-us.html
  - no-cache, cosi' ogni refresh mostra subito le modifiche
  - 404.html usata come pagina di errore se presente
"""

import http.server
import os
import socketserver
import sys
import threading
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def translate_path(self, path):
        local = Path(super().translate_path(path))
        if local.is_dir() and (local / "index.html").is_file():
            return str(local / "index.html")
        if not local.exists() and not path.rstrip("/").endswith((".html", "/")):
            # /it/about-us -> /it/about-us.html
            html = local.with_suffix(".html")
            if html.is_file():
                return str(html)
        return str(local)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        super().end_headers()

    def send_error(self, code, message=None, explain=None):
        custom = ROOT / "404.html"
        if code == 404 and custom.is_file():
            body = custom.read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)
            return
        super().send_error(code, message, explain)

    def log_message(self, fmt, *args):
        sys.stderr.write("  %s\n" % (fmt % args))


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 128  # il default (5) rifiuta connessioni quando la pagina carica molte immagini


def main():
    args = [a for a in sys.argv[1:] if a != "--no-open"]
    open_browser = "--no-open" not in sys.argv
    port = int(args[0]) if args else int(os.environ.get("PORT", 8000))

    try:
        httpd = Server(("127.0.0.1", port), Handler)
    except OSError as e:
        sys.exit(f"Impossibile aprire la porta {port}: {e}\nProva: python3 scripts/serve.py {port + 1}")

    url = f"http://localhost:{port}/"
    print(f"Servo {ROOT}")
    print(f"→ {url}   (Ctrl+C per fermare)")
    if open_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer fermato.")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
