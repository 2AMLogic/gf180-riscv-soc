"""scripts/fetch-import.sh is a local variant, not a stamped copy.

    python3 -I verification/tools/tests/test_fetch_import.py

The origin masters the fetcher (spec/archtest-decision.md). The local file is
the origin's at sky130-riscv-soc 92cc92e plus the two download guards that its
0867839 dropped, so that a failed download is exit 1 with a FAIL line, as the
file's own header promises, and with hashlib.file_digest (Python 3.11) replaced
by a loop, so the file runs on the Python 3.10 that CI's signoff job pins. This
pins exactly what differs, so the file cannot drift further by accident: with
the four local hunks removed (the header note, the two guards and the digest
loop), its bytes must hash to the origin's file at 92cc92e. The per-file guard
is exercised here; the archive one, and the digest loop, by test_fetch_arch_test.py.
"""
import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "scripts" / "fetch-import.sh"

ORIGIN_COMMIT = "92cc92ea21f1e17e2dec0095e897c367c7329da3"
ORIGIN_SHA256 = "2d15ca8849fe997159df8263c7fe1c22741e9f322fb0da26832dc496e1f800f8"

# (local text, origin text): each local text appears once and is put back as the origin text.
HUNKS = [
    ("""# by verification/tools/tests/test_fetch_cve2.sh.
#
# Local copy, not stamped (spec/archtest-decision.md): sky130-riscv-soc
# 92cc92e with the two guards its 0867839 dropped restored, so that a failed
# download is exit 1 with a FAIL line, as the header above promises, and with
# hashlib.file_digest (Python 3.11) replaced by a loop, so the file runs on the
# Python 3.10 that .github/workflows/signoff.yml pins.
set -euo pipefail
""", """# by verification/tools/tests/test_fetch_cve2.sh.
set -euo pipefail
"""),
    ("""    if ! curl -fsSL --retry 2 -o "$STAGE/archive.tar.gz" "$ARCHIVE"; then
        echo "FAIL  archive download failed ($ARCHIVE)" >&2
        exit 1
    fi
""", """    curl -fsSL --retry 2 -o "$STAGE/archive.tar.gz" "$ARCHIVE"
"""),
    ("""        if ! curl -fsS --retry 2 -o "$dest" "$BASE_URL/$COMMIT/$path"; then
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
    def test_the_file_is_the_origin_s_plus_the_documented_hunks(self):
        text = SCRIPT.read_text()
        for local, origin in HUNKS:
            self.assertEqual(text.count(local), 1, local)
            text = text.replace(local, origin)
        self.assertEqual(hashlib.sha256(text.encode()).hexdigest(), ORIGIN_SHA256)

    def test_a_failed_per_file_download_exits_one_and_names_the_file(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            model = b"module sram; endmodule\n"
            (root / "reuse.lock.json").write_text(json.dumps({"imports": [
                {"from": "owner/repo", "commit": "0123456789abcdef0123456789abcdef01234567", "mode": "fetched",
                 "files": [{"upstream": "views/a.v", "sha256": hashlib.sha256(model).hexdigest()}]}]}))
            out = root / "out"
            base = f"file://{root}/mirror"
            r = subprocess.run(
                [str(SCRIPT), "--import", "owner/repo", "--lock", str(root / "reuse.lock.json"),
                 "--out", str(out), "--base-url", base, "--layout", "flat", "--label", "fixture"],
                capture_output=True, text=True, check=False,
                env={"PATH": "/usr/bin:/bin", "TMPDIR": str(root / "no-tmp")})
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertIn("FAIL  views/a.v: download failed ("
                          f"{base}/0123456789abcdef0123456789abcdef01234567/views/a.v)", r.stderr)
            self.assertFalse(out.exists())
            self.assertEqual(list(root.glob(".fetch-import.*")), [])


if __name__ == "__main__":
    unittest.main()
