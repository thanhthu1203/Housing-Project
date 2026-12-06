"""Serve the static D3 app using Python's standard library."""

from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import argparse

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--host", default="127.0.0.1")
p.add_argument("--port", type=int, default=8000)
a = p.parse_args()
print(f"HouseLens: http://{a.host}:{a.port}", flush=True)
ThreadingHTTPServer(
    (a.host, a.port),
    partial(
        SimpleHTTPRequestHandler,
        directory=str(Path(__file__).resolve().parents[1] / "dist"),
    ),
).serve_forever()
