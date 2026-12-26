"""A loopback HTTP upstream for the fetch tests: test_fetch_import.py (the
per-file download) and test_fetch_arch_test.py (the archive download).

Upstream serves `files` ({request path: bytes}) on 127.0.0.1, at a port the OS
picks, and answers the first `outages` requests with 503 Service Unavailable,
as raw.githubusercontent.com did for a few seconds during one CI run (#254);
`outages=None` answers every request so. `hits` holds the path of every
request, one entry per attempt, so a test can count the attempts a download
made. No network: the server and curl's client run on the same host, and curl
makes its attempts one at a time.
"""
import http.server
import threading


class Upstream:
    def __init__(self, files, outages=0):
        self.files, self.outages, self.hits = files, outages, []
        upstream = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                upstream.hits.append(self.path)
                if upstream.outages is None or len(upstream.hits) <= upstream.outages:
                    status, body = 503, b""
                elif self.path in upstream.files:
                    status, body = 200, upstream.files[self.path]
                else:
                    status, body = 404, b""
                self.send_response(status)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        self.server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()

    @property
    def url(self):
        return f"http://127.0.0.1:{self.server.server_address[1]}"

    def close(self):
        self.server.shutdown()
        self.server.server_close()
