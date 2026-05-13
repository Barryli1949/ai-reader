from __future__ import annotations

import os
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser

import uvicorn

from .app import create_app


def open_browser(url: str) -> None:
    if webbrowser.open(url, new=2):
        return
    if sys.platform == "darwin":
        subprocess.Popen(["open", url])
    elif sys.platform.startswith("win"):
        os.startfile(url)  # type: ignore[attr-defined]
    else:
        print(f"Open this URL in your browser: {url}")


def wait_and_open(url: str) -> None:
    for _ in range(80):
        try:
            urllib.request.urlopen(url, timeout=1).read()
            open_browser(url)
            return
        except Exception:
            time.sleep(0.25)
    print(f"Server is running, but readiness check timed out. Open: {url}")


def main() -> int:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("127.0.0.1", 0))
    sock.listen(128)
    port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    print("BookLab AI Reader is running.")
    print(f"URL: {url}")
    print("Press Ctrl+C to stop.")

    if os.environ.get("BOOKLAB_OPEN_BROWSER") == "1":
        threading.Thread(target=wait_and_open, args=(url,), daemon=True).start()

    config = uvicorn.Config(create_app(), host="127.0.0.1", port=port, log_level="info")
    server = uvicorn.Server(config)
    try:
        server.run(sockets=[sock])
    except KeyboardInterrupt:
        print("\nStopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
