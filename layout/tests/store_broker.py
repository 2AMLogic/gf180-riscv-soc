#!/usr/bin/env python3
"""A test artifact store for the store-held route tests: a local stand-in for
the fleet's artifact broker and the object store behind it.

    python3 -I layout/tests/store_broker.py DIR [PORT_FILE]

It speaks the wire contract `klt artifact` uses: `POST /v1/{put,get,stat}`
with `{"kind", "repo", "sha256", "size"}` answers a key and, for put and get,
a URL on this same server that takes the bytes. Objects are files under DIR
named by their key, so a test removes or alters one to stand for a lost or a
corrupt object. It listens on 127.0.0.1 only, on a port it writes to
PORT_FILE. It is a fixture: an `ok` it supports says nothing about the fleet
store, and a verification made against it reads exactly like one made against
the real store. klt ships no test store of its own
(2AMLogic/klayout-tools#12467).
"""
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def object_key(repo, sha256):
    return f"evidence/{repo.replace('/', '__')}/{sha256[:2]}/{sha256}"


class Store(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, directory):
        super().__init__(("127.0.0.1", 0), Handler)
        self.directory = Path(directory)

    @property
    def url(self):
        return f"http://127.0.0.1:{self.server_address[1]}"

    def path_of(self, key):
        return self.directory / key

    def start(self):
        threading.Thread(target=self.serve_forever, daemon=True).start()
        return self


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def answer(self, status, body=b"", content_type="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        return self.rfile.read(int(self.headers.get("Content-Length") or 0))

    def do_POST(self):
        operation = self.path.rsplit("/", 1)[-1]
        request = json.loads(self.body() or b"{}")
        if not self.path.startswith("/v1/") or operation not in ("put", "get", "stat"):
            return self.answer(404, {"error": "no_route", "message": self.path})
        key = object_key(request["repo"], request["sha256"])
        stored = self.server.path_of(key)
        exists = stored.is_file()
        reply = {"key": key, "exists": exists}
        if exists:
            reply["size"] = stored.stat().st_size
        if operation == "get" and not exists:
            return self.answer(404, {"error": "not_found", "message": "no such object"})
        if operation == "get" or (operation == "put" and not exists):
            reply.update(method=operation.upper(), url=f"{self.server.url}/objects/{key}")
        self.answer(200, reply)

    def do_PUT(self):
        stored = self.server.path_of(self.path.removeprefix("/objects/"))
        stored.parent.mkdir(parents=True, exist_ok=True)
        stored.write_bytes(self.body())
        self.answer(200)

    def do_GET(self):
        stored = self.server.path_of(self.path.removeprefix("/objects/"))
        if not stored.is_file():
            return self.answer(404, {"error": "not_found", "message": "no such object"})
        self.answer(200, stored.read_bytes(), "application/octet-stream")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit("usage: store_broker.py DIR [PORT_FILE]")
    store = Store(sys.argv[1])
    if len(sys.argv) == 3:
        Path(sys.argv[2]).write_text(f"{store.server_address[1]}\n")
    print(store.url, flush=True)
    store.serve_forever()
