"""Index local articles and candidate figures for manual reading."""
from pathlib import Path
import csv
import re
import sys
import pymupdf

project = Path(sys.argv[1])
library = Path(sys.argv[2]) if len(sys.argv) > 2 else project / "pdf"
if not library.is_dir():
    sys.exit(f"Missing PDF directory: {library}")
with (project / "page_index.tsv").open("w", encoding="utf8", newline="") as output:
    writer = csv.writer(output, delimiter="\t")
    writer.writerow(["paper", "page", "characters", "figures", "topics", "preview"])
    for path in sorted(library.rglob("*.pdf")):
        try:
            with path.open("rb") as stream:
                if stream.read(5) != b"%PDF-":
                    raise ValueError("invalid PDF header")
            with pymupdf.open(path) as document:
                for page in document:
                    text = " ".join(page.get_text().split())
                    figures = re.findall(r"\bfig(?:ure)?\.?\s*S?\d+[a-z]?", text, re.I)
                    topics = re.findall(r"\b(?:phylogen\w+|synten\w+|WGD|WGT|Ks|ASTRAL|RAxML|hybrid\w*)\b", text, re.I)
                    writer.writerow([path.stem, page.number + 1, len(text),
                                     ", ".join(sorted(set(figures))), ", ".join(sorted(set(topics))),
                                     text[:130] if len(text) > 80 else "Visual review required"])
        except (ValueError, RuntimeError, OSError) as error:
            writer.writerow([path.stem, 0, 0, "", "", str(error)])
