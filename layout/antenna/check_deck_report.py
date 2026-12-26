"""Normalize shared host paths in a KLayout report and log, then open the final database."""
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from klayout.rdb import ReportDatabase


def main():
    report, log = (Path(name) for name in sys.argv[1:3])
    top, root, repo = sys.argv[3:]
    for path in (report, log):
        text = path.read_text(encoding="utf-8")
        for original, replacement in ((root, "[PDK_ROOT]"), (repo, "[REPO]")):
            text = text.replace(escape(original) if path == report else original, replacement)
        if path == log:
            text = re.sub(r"[ \t]+(?=\n|$)", "", text)
        path.write_text(text, encoding="utf-8")

    database = ReportDatabase()
    database.load(str(report))
    if database.top_cell_name != top:
        sys.exit(f"{report}: expected report top cell {top}, got {database.top_cell_name!r}")
    print(database.num_items())


if __name__ == "__main__":
    main()
