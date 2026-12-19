"""Verify Kew figures and tip inventories independently of the R plotter."""

import argparse
import csv
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pymupdf


def check_rank(folder, rank, expected, retained):
    newick = (folder / f"{rank}.nwk").read_text(encoding="utf-8")
    tips = re.findall(r"(?<=[(,])[^(),:;]+", newick)
    if len(tips) != len(expected) or set(tips) != expected:
        raise ValueError(f"{rank}: inconsistent Newick tips")
    svg = ET.parse(folder / f"{rank}.svg")
    labels = {node.text for node in svg.iter() if node.tag.endswith("}text")}
    if len(tips) <= 600 and not all(name.replace("_", " ") in labels for name in tips):
        raise ValueError(f"{rank}: missing SVG label")
    if len(svg.findall(".//{*}line")) < len(tips):
        raise ValueError(f"{rank}: too few branch segments")
    count = f"{len(tips):,}"
    with pymupdf.open(folder / f"{rank}.pdf") as doc:
        page = doc[0]
        text = page.get_text()
        if len(doc) != 1 or count not in labels or count not in text or "Angiosperms353" not in text:
            raise ValueError(f"{rank}: missing count or nuclear source")
        if any(not page.rect.contains(w[:4]) for w in page.get_text("words")):
            raise ValueError(f"{rank}: text outside page")
    audit = folder / "rank_events.tsv"
    if audit.exists():
        with audit.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream, delimiter="\t"):
                if row["rank"] == rank and row["status"] == "placed":
                    if row["id"] not in labels or row["id"] not in text:
                        raise ValueError(f"{rank}: missing event label {row['id']}")
    if rank == "species":
        html = (folder / "species.html").read_text(encoding="utf-8")
        tree = json.loads(html.split("const tree = ", 1)[1].split(";\n", 1)[0])
        if tree["names"] != [tip.replace("_", " ") for tip in tips]:
            raise ValueError("Interactive view differs from Newick")
        # Earlier radial-only exports contained just one grouping column.
        keys = ("group",) if "group" in tree else ("order", "family")
        for key in keys:
            column = key
            if key == "group":
                column = "family" if len({row["order"] for row in retained}) == 1 else "order"
            if tree[key] != [row[column] for row in retained]:
                raise ValueError(f"Interactive {key} filter differs from sample metadata")
    print(f"{rank}: {count} tips OK")


def main():
    ranks = ("order", "family", "species")
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("level", nargs="?", choices=("all", *ranks), default="all")
    args = parser.parse_args()
    with (args.folder / "samples.tsv").open(encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    retained = [row for row in rows if row["status"] == "retained"]
    orders = {row["order"] for row in retained}
    if len(orders) == 1:
        orders = {row["order"] for row in rows if row["status"] != "outgroup"}
    expected = {
        "order": orders,
        "family": {row["family"] for row in retained},
        "species": {row["species"].replace(" ", "_") for row in retained},
    }
    if not retained or len(retained) != len(expected["species"]):
        raise ValueError("Invalid species representatives")
    for rank in ranks if args.level == "all" else (args.level,):
        check_rank(args.folder, rank, expected[rank], retained)


if __name__ == "__main__":
    main()
