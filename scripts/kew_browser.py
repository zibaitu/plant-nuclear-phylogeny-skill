"""Reuse an audited full Kew viewer, optionally marking exact project names."""

import argparse
from collections import Counter
from datetime import datetime
import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import webbrowser
from pathlib import Path
from contextlib import contextmanager

import zipfile
from kew_events import export_events, project_events, read_rows
from kew_public import base_tree, checked, combined, version


SCRIPTS = Path(__file__).resolve().parent
CACHE = Path(os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
INDEX = CACHE / "plant-nuclear-phylogeny" / "kew-4.0-view.json"
LIBRARY = INDEX.parent / "polyploidy" / "library.json"


def library(record):
    if LIBRARY.exists():
        return json.loads(LIBRARY.read_text(encoding="utf-8"))
    return dict(projects=record.get("events", {}), sources={}, reviews={}, papers={}, searches={}, files={})


def save_library(db):
    LIBRARY.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(db, ensure_ascii=False, indent=2).encode()
    if LIBRARY.exists():
        old = LIBRARY.read_bytes()
        if data == old:
            return
        history = LIBRARY.parent / "history"
        history.mkdir(exist_ok=True)
        replace_file(history / (hashlib.sha256(old).hexdigest()+".json"), old)
    replace_file(LIBRARY, data)


def read_tree(html):
    tree, _ = json.JSONDecoder().raw_decode(html.split("const tree = ", 1)[1])
    return tree


@contextmanager
def index_lock():
    INDEX.parent.mkdir(parents=True, exist_ok=True)
    with INDEX.with_suffix(".lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def replace_file(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(content)
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def catalog_data():
    """Summarize the bundled evidence independently of local overlays and filters."""
    meta = version()
    release, stamp = meta["release"].rsplit("-", 1)
    refs = read_rows(checked("references.tsv"))
    events = read_rows(checked("events.tsv"))
    grades = Counter(row["grade"] for row in events)
    if len(events) != meta["count"] or any(row["status"] != "confirmed" for row in events):
        raise ValueError("Inconsistent public event catalog")
    dois = {row["doi"].strip().lower() for row in refs}
    preprints = {row["doi"].strip().lower() for row in refs if row["publication"] == "preprint"}
    taxa = read_rows(checked("taxonomy.tsv"))
    names = {row["name"]: row["zh"] for row in taxa if row["zh"]}
    aliases = {row["name"]: row["aliases"].split("|") for row in taxa if row["aliases"]}
    info = dict(version=release, date=datetime.strptime(stamp, "%Y%m%d").date().isoformat(),
                kew=meta["kew"], events=len(events), grades=dict(sorted(grades.items())),
                references=len(dois), links=len(refs), preprints=len(preprints),
                genera=sum(" " not in name for name in names), aliases=sum(map(len, aliases.values())))
    return dict(catalog=info, names=names, aliases=aliases)


def node_evidence(tree):
    """Match each displayed bifurcation to the same split in the full Kew tree."""
    reference = base_tree()
    data = json.loads(checked("nodes.json").read_text(encoding="utf-8"))
    dates = {i: values for i, *values in data["dates"]}
    offset = len(reference["names"])
    # A subset renumbers nodes. Project the full tree onto the retained tips,
    # dropping empty sides, then compare both children in the original leaf order.
    ranks = {name: i for i, name in enumerate(tree["names"])}

    def splits(t):
        span = {i: (ranks[name], ranks[name]) for i, name in enumerate(t["names"]) if name in ranks}
        result = {}
        for parent, child in reversed(list(zip(t["parent"], t["child"]))):
            if child not in span:
                continue
            if parent not in span:
                span[parent] = span[child]
                continue
            low, end = span[child]
            mid, high = span[parent]
            if mid != end + 1:
                raise ValueError("Unexpected Kew leaf order or split in node annotation")
            span[parent] = low, high
            result[low, mid, high] = parent
        return result

    full = splits(reference)
    view = splits(tree)
    if full.keys() != view.keys() or len(view) != len(ranks)-1:
        raise ValueError("Node evidence requires a verified Kew 4.0 subtree")
    sampled = [ranks[reference["names"][i]] for i in data["sampled"] if reference["names"][i] in ranks]
    nodes = {i: [full[key], data["lpp"][full[key]-offset], *dates.get(full[key], [])]
             for key, i in view.items()}
    return dict(nodes=nodes, datedTips=sampled)


def viewer_revision():
    template = (SCRIPTS / "kew_view.html").read_bytes()
    return hashlib.sha256(template).hexdigest() + ":" + version()["sha256"]["nodes.json"]


def render(tree):
    template = (SCRIPTS / "kew_view.html").read_text(encoding="utf-8")
    catalog = json.dumps(dict(catalog_data(), **node_evidence(tree)), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    template = template.replace("/* CATALOG_DATA */", f"const publicData = {catalog};")
    data = json.dumps(tree, separators=(",", ":")).replace("<", "\\u003c")
    return template.replace("/* TREE_DATA */", f"const tree = {data};").encode("utf-8")


def refresh(viewer, tree, record, db=None):
    # Store names locally so re-registering a tree never relies on old tip positions.
    projects = record.setdefault("projects", {})
    positions = {name: i for i, name in enumerate(tree["names"])}
    if not projects:
        initial = tree.get("cumulative", tree.get("defaultMarked", []))
        if initial:
            projects["initial"] = [tree["names"][i] for i in initial]
            record["current"] = "initial"
    tree.pop("defaultMarked", None)
    tree["cumulative"] = sorted({positions[n] for names in projects.values() for n in names if n in positions})
    current = projects.get(record.get("current"), [])
    tree["current"] = sorted(positions[n] for n in current if n in positions)
    tree["marked"] = []
    tree.pop("projectView", None)
    if db is None:
        db = library(record)
    tree["events"] = combined(tree, db, record.get("current"))
    tree["publicVersion"] = version()["release"]
    record["release"] = tree["publicVersion"]
    save_library(db)
    record.pop("events", None)
    content = render(tree)
    record["viewerRevision"] = viewer_revision()
    digest = hashlib.sha256(content).hexdigest()
    if record.get("sha256") != digest:
        # Either checksum is recoverable if the process stops between the two renames.
        record["previous"] = record.get("sha256")
        record["sha256"] = digest
        replace_file(INDEX, json.dumps(record).encode())
        replace_file(viewer, content)
        record.pop("previous")
    replace_file(INDEX, json.dumps(record).encode())
    with tempfile.TemporaryDirectory(dir=viewer.parent) as tmp:
        path = Path(tmp) / "event_mapping.tsv"
        export_events(path, tree["events"])
        os.replace(path, viewer.parent / path.name)
    return viewer


def register(folder):
    folder = folder.resolve()
    review = (folder / "review.md").read_text(encoding="utf-8").splitlines()
    if "# Kew Tree of Life Explorer 4.0" not in review or "Scope: all" not in review:
        sys.exit("Expected a full Kew 4.0 result.")
    viewer = folder / "species.html"
    content = viewer.read_bytes()
    tree = read_tree(content.decode("utf-8"))
    if not {"order", "family"}.issubset(tree):
        sys.exit("KEW_BASE_REQUIRED: generate a full viewer with taxonomic filters.")
    if len(tree["names"]) != 20375 or tree["marked"] or (folder / "project_matches.tsv").exists():
        sys.exit("Expected the complete, unmarked species tree.")
    subprocess.run([sys.executable, "-X", "utf8", SCRIPTS / "check_kew.py", folder], check=True)
    record = json.loads(INDEX.read_text(encoding="utf-8")) if INDEX.exists() else {}
    record.update(viewer=str(viewer), sha256=hashlib.sha256(content).hexdigest(), managed=False)
    return refresh(viewer, tree, record)


def load_viewer():
    if not INDEX.exists():
        return initialize()
    try:
        record = json.loads(INDEX.read_text(encoding="utf-8"))
        viewer = Path(record["viewer"])
        content = viewer.read_bytes()
        digest = hashlib.sha256(content).hexdigest()
        if digest in (record["sha256"], record.get("previous")):
            if record.get("managed") and record.get("release") != version()["release"]:
                return initialize(record)
            tree = read_tree(content.decode("utf-8"))
            if ("previous" in record or "projects" not in record or record.get("release") != version()["release"]
                    or record.get("viewerRevision") != viewer_revision()):
                record.pop("previous", None)
                record["sha256"] = digest
                refresh(viewer, tree, record)
            return viewer, tree, record
    except (OSError, ValueError, KeyError, TypeError):
        pass
    sys.exit("KEW_BASE_REQUIRED: register a verified full Kew 4.0 directory.")


def initialize(previous=None):
    # Never point the writable user index at a file inside the installed skill.
    folder = Path(tempfile.mkdtemp(prefix="Kew-4.0-",dir=INDEX.parent))
    for name in ("kew/base.zip","kew/figures.zip"):
        with zipfile.ZipFile(checked(name)) as archive:
            for member in archive.namelist():
                if member != "species.json" and Path(member).name == member:
                    replace_file(folder/member,archive.read(member))
    viewer = folder/"species.html"
    tree = base_tree()
    record = dict(previous or {"projects": {}}, viewer=str(viewer), managed=True)
    record.pop("sha256", None)
    record.pop("previous", None)
    refresh(viewer,tree,record)
    return viewer,tree,record


def mark_project(viewer, tree, record, project, output):
    lookup = {name: i for i, name in enumerate(tree["names"]) if not name.endswith(" sp.")}
    matches = []
    marked = set()
    with project.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream, delimiter="\t")
        if not {"id", "scientific_name"}.issubset(rows.fieldnames or []):
            sys.exit("Expected id and scientific_name in the project table.")
        for row in rows:
            name = (row["scientific_name"] or "").replace("_", " ").strip()
            if not name or not (row["id"] or "").strip():
                sys.exit(f"Missing ID or scientific name at line {rows.line_num}.")
            if name in lookup:
                marked.add(lookup[name])
            matches.append((row["id"], name, "species_name_match" if name in lookup else "unmatched"))
    if not matches:
        sys.exit("Empty project table.")
    if output.exists():
        sys.exit(f"Choose a new project view directory: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "view"
        stage.mkdir()
        with (stage / "project_matches.tsv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t")
            writer.writerow(["id", "scientific_name", "status"])
            writer.writerows(matches)
        key = os.path.normcase(str(project.resolve()))
        record.setdefault("projects", {})[key] = [tree["names"][i] for i in sorted(marked)]
        record["current"] = key
        db = library(record)
        db["projects"][key] = project_events(project.parent, matches)
        refresh(viewer, tree, record, db)
        events = [dict(e, id=e.get("project_id",e["id"])) for e in tree["events"] if e["current"]]
        export_events(stage / "event_mapping.tsv", events)
        export_events(stage / "visible_events.tsv", [e for e in tree["events"] if e["current"] or e.get("public")])
        tree["marked"] = tree["current"]
        tree["projectView"] = True
        (stage / "species.html").write_bytes(render(tree))
        stage.rename(output)
    missing = sum(status == "unmatched" for _, _, status in matches)
    print(f"Matched {len(matches) - missing}/{len(matches)} rows, {len(marked)} distinct tips, {missing} unmatched.")
    print(f"Cumulative: {len(tree['cumulative'])} distinct tips.")
    print(f"Events placed: {sum(not e['reason'] for e in events)}/{len(events)}. See {output / 'event_mapping.tsv'}")
    print(f"Public events placed: {sum(bool(e.get('public')) and not e['reason'] for e in tree['events'])}")
    print(output / "project_matches.tsv")
    return output / "species.html"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--register", type=Path)
    mode.add_argument("--project", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    if bool(args.project) != bool(args.output):
        parser.error("Use --project and --output together.")
    with index_lock():
        if args.register:
            viewer = register(args.register)
        else:
            viewer, tree, record = load_viewer()
            if args.project:
                viewer = mark_project(viewer, tree, record, args.project, args.output.resolve())
    print(viewer)
    if args.open and not webbrowser.open(viewer.as_uri()):
        print("Open the HTML file above in a browser.")


if __name__ == "__main__":
    main()
