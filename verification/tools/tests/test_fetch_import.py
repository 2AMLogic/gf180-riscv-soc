"""scripts/fetch-import.sh is a local variant, not a stamped copy.

    python3 -I verification/tools/tests/test_fetch_import.py

The origin masters the fetcher (spec/archtest-decision.md). The local file is
the origin's at sky130-riscv-soc 92cc92e plus the two download guards that its
0867839 dropped, so that a failed download is exit 1 with a FAIL line, as the
file's own header promises; with hashlib.file_digest (Python 3.11) replaced by
a loop, so the file runs on the Python 3.10 that CI's signoff job pins; and
with the retry budget of both downloads widened (#254). This pins exactly what
differs, so the file cannot drift further by accident: with the five local
hunks removed (the header note, the retry budget, the two guards and the digest
loop), its bytes must hash to the origin's file at 92cc92e.

The per-file download is exercised here: its failure contract against a
file:// mirror that has no such file, and its retry budget against the loopback
HTTP upstream of loopback_http.py, which answers 503 a set number of times
before serving the pinned bytes. The retry delay is a whole second at least,
so these tests set FETCH_IMPORT_RETRY_DELAY=1 rather than wait out the backoff
of 1, 2, 4, 8, 16 and 32 s that a real download gets. The archive guard, the
digest loop and the archive path's retry budget are exercised by
test_fetch_arch_test.py.
"""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "scripts" / "fetch-import.sh"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import loopback_http  # noqa: E402

ORIGIN_COMMIT = "92cc92ea21f1e17e2dec0095e897c367c7329da3"
ORIGIN_SHA256 = "2d15ca8849fe997159df8263c7fe1c22741e9f322fb0da26832dc496e1f800f8"

COMMIT = "0123456789abcdef0123456789abcdef01234567"
MODEL = b"module sram; endmodule\n"
PATH = "views/a.v"
RETRIES = 6  # curl --retry in scripts/fetch-import.sh

# (local text, origin text): each local text appears once and is put back as the origin text.
HUNKS = [
    ("""# by verification/tools/tests/test_fetch_cve2.sh.
#
# Local copy, not stamped (spec/archtest-decision.md): sky130-riscv-soc
# 92cc92e with the two guards its 0867839 dropped restored, so that a failed
# download is exit 1 with a FAIL line, as the header above promises, with
# hashlib.file_digest (Python 3.11) replaced by a loop, so the file runs on the
# Python 3.10 that .github/workflows/signoff.yml pins, and with the retry
# budget of both downloads widened (CURL, below), which the origin left at
# curl's --retry 2.
set -euo pipefail
""", """# by verification/tools/tests/test_fetch_cve2.sh.
set -euo pipefail
"""),
    ("""ARCHIVE="${pin[1]}"

# A short outage of the host (raw.githubusercontent.com answered 503 for a few
# seconds, #254) outlasted the origin's --retry 2: three attempts in 3 s. A
# transient failure (a timeout, an HTTP 408, 429, 500, 502, 503 or 504; a 404
# is final) is retried up to six times more, 1, 2, 4, 8, 16 and 32 s later, so
# one download holds for at most 63 s and then fails as before.
# FETCH_IMPORT_RETRY_DELAY (whole seconds) replaces that backoff with a fixed
# delay; the tests use it.
CURL=(curl -fsS --retry 6)
[[ -z "${FETCH_IMPORT_RETRY_DELAY:-}" ]] || CURL+=(--retry-delay "$FETCH_IMPORT_RETRY_DELAY")

if [[ "$ARCHIVE" != "-" ]]; then
""", """ARCHIVE="${pin[1]}"

if [[ "$ARCHIVE" != "-" ]]; then
"""),
    ("""    if ! "${CURL[@]}" -L -o "$STAGE/archive.tar.gz" "$ARCHIVE"; then
        echo "FAIL  archive download failed ($ARCHIVE)" >&2
        exit 1
    fi
""", """    curl -fsSL --retry 2 -o "$STAGE/archive.tar.gz" "$ARCHIVE"
"""),
    ("""        if ! "${CURL[@]}" -o "$dest" "$BASE_URL/$COMMIT/$path"; then
            echo "FAIL  $path: download failed ($BASE_URL/$COMMIT/$path)" >&2
            exit 1
        fi
""", """        curl -fsS --retry 2 -o "$dest" "$BASE_URL/$COMMIT/$path"
"""),
    ("""            with dest.open("rb") as src:
                hashed = hashlib.sha256()
                for chunk in iter(lambda: src.read(1 << 20), b""):
                    hashed.update(chunk)
                digest = hashed.hexdigest()
""", """            with dest.open("rb") as src:
                digest = hashlib.file_digest(src, "sha256").hexdigest()
"""),
]


class FetchImport(unittest.TestCase):
    def fetch(self, root, base_url):
        """Run the per-file download of views/a.v from base_url into root/out
        with the retry delay at its minimum; the lock is a fixture beside it."""
        (root / "reuse.lock.json").write_text(json.dumps({"imports": [
            {"from": "owner/repo", "commit": COMMIT, "mode": "fetched",
             "files": [{"upstream": PATH, "sha256": hashlib.sha256(MODEL).hexdigest()}]}]}))
        return subprocess.run(
            [str(SCRIPT), "--import", "owner/repo", "--lock", str(root / "reuse.lock.json"),
             "--out", str(root / "out"), "--base-url", base_url, "--layout", "flat", "--label", "fixture"],
            capture_output=True, text=True, check=False,
            env={"PATH": "/usr/bin:/bin", "TMPDIR": str(root / "no-tmp"), "FETCH_IMPORT_RETRY_DELAY": "1"})

    def test_the_file_is_the_origin_s_plus_the_documented_hunks(self):
        text = SCRIPT.read_text()
        for local, origin in HUNKS:
            self.assertEqual(text.count(local), 1, local)
            text = text.replace(local, origin)
        self.assertEqual(hashlib.sha256(text.encode()).hexdigest(), ORIGIN_SHA256)

    def test_a_failed_per_file_download_exits_one_and_names_the_file(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            base = f"file://{root}/mirror"
            r = self.fetch(root, base)
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertIn("FAIL  views/a.v: download failed ("
                          f"{base}/0123456789abcdef0123456789abcdef01234567/views/a.v)", r.stderr)
            self.assertFalse((root / "out").exists())
            self.assertEqual(list(root.glob(".fetch-import.*")), [])

    def test_three_503s_then_the_file_publishes_the_tree_in_one_invocation(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            upstream = loopback_http.Upstream({f"/{COMMIT}/{PATH}": MODEL}, outages=3)
            self.addCleanup(upstream.close)
            r = self.fetch(root, upstream.url)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual((root / "out" / "a.v").read_bytes(), MODEL)
            self.assertIn(f"ok    fetched 1 fixture files @ {COMMIT} into {root / 'out'}", r.stdout)
            self.assertEqual(upstream.hits, [f"/{COMMIT}/{PATH}"] * 4)

    def test_persistent_503s_exhaust_the_retry_budget_and_leave_the_old_tree(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "out").mkdir()
            (root / "out" / "a.v").write_bytes(b"// from an earlier fetch\n")
            upstream = loopback_http.Upstream({f"/{COMMIT}/{PATH}": MODEL}, outages=None)
            self.addCleanup(upstream.close)
            r = self.fetch(root, upstream.url)
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertIn("FAIL  views/a.v: download failed ("
                          f"{upstream.url}/{COMMIT}/{PATH})", r.stderr)
            self.assertEqual(r.stderr.count("curl: (22) The requested URL returned error: 503"), RETRIES + 1)
            self.assertEqual((root / "out" / "a.v").read_bytes(), b"// from an earlier fetch\n")
            self.assertEqual(list(root.glob(".fetch-import.*")), [])
            self.assertEqual(upstream.hits, [f"/{COMMIT}/{PATH}"] * (RETRIES + 1))


if __name__ == "__main__":
    unittest.main()
