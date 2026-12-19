"""Project reviewed full-tree events only onto complete groups in each Kew tree."""
import csv
import json
import os
import sys
from pathlib import Path

from kew_browser import library, read_tree, render
from kew_events import export_events, locate, project_events, read_rows
from kew_public import base_tree, combined, version


def prepare(folder, project):
    tree = base_tree()
    db = library({}) if os.environ.get("KEW_PUBLIC_ONLY") != "1" else dict(projects={}, reviews={})
    current = None
    if project:
        current = os.path.normcase(str(project.resolve()))
        matches = [(r["id"], r["scientific_name"], r["status"])
                   for r in read_rows(folder / "project_matches.tsv")]
        db["projects"][current] = project_events(project.parent, matches)
    events = combined(tree, db, current)
    (folder / "layers.json").write_text(json.dumps(events), encoding="utf-8")
    with (folder / "layers.tsv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, delimiter="\t")
        writer.writerow(["rank","id","factor","slot","total","parallel","targets"])
        for e in events:
            if e["reason"]:
                continue
            tips = set(e["names"])
            for rank in ("order","family","species"):
                if rank == "species":
                    groups = tips
                else:
                    pairs = list(zip(tree["names"],tree[rank]))
                    groups = {g for n,g in pairs if n in tips}
                    if any(g in groups and n not in tips for n,g in pairs):
                        groups = set()
                writer.writerow([rank,e["id"],e["factor"],e.get("slot",0),e.get("total",1),
                                 int(e.get("parallel",False)),"|".join(sorted(groups))])


def finish(folder):
    events = json.loads((folder / "layers.json").read_text(encoding="utf-8"))
    viewer = folder / "species.html"
    if viewer.exists():
        tree = read_tree(viewer.read_text(encoding="utf-8"))
        names = set(tree["names"])
        subset = [e for e in events if names.intersection(e["names"])]
        events = locate(tree, dict(events={"display":subset}, current=None))
        tree.update(events=events, publicVersion=version()["release"])
        viewer.write_bytes(render(tree))
    export_events(folder / "event_mapping.tsv", events)
    for name in ("layers.json","layers.tsv"):
        (folder / name).unlink()


if __name__ == "__main__":
    folder = Path(sys.argv[2])
    if sys.argv[1] == "prepare":
        prepare(folder, Path(sys.argv[3]) if len(sys.argv) == 4 else None)
    else:
        finish(folder)
