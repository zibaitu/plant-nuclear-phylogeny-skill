"""Maintain an offline evidence library. Only explicit scientific reviews can promote public leads."""
import argparse
import csv
import json
import os
import re
from datetime import date, timedelta
from pathlib import Path

import kew_browser as kb
from kew_events import read_rows, project_events, locate, series_fields
from wgd_sources import sources, literature


def import_reviews(db, path, tree):
    rows = read_rows(path)
    if not rows or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("A review batch requires unique event IDs")
    for r in rows:
        key, status = r["id"], r["status"]
        links = sorted(set(filter(None, r["source_ids"].split("|"))))
        if not key or not r["decision"].strip() or status not in ("confirmed","pending","excluded"):
            raise ValueError("Missing ID, status or decision: " + key)
        if any(s not in db["sources"] for s in links):
            raise ValueError("Unknown source ID: " + key)
        grade = r.get("grade", "")
        if grade and grade not in (("A","B") if status == "confirmed" else ("C","D")):
            raise ValueError("Evidence grade inconsistent with review status: " + key)
        review = dict(status=status, links=links, decision=r["decision"], record=r)
        if status == "confirmed":
            if not tree:
                raise ValueError("Register a full Kew tree to verify scope")
            if any(db["sources"][s]["scope"] != "angiosperm" for s in links):
                raise ValueError("Check sample classification before approval: " + key)
            if (r["nuclear_review"] != "passed" or not all(r[field].strip() for field in
                    ("name","evidence","reference","figure","scope_basis")) or
                    not re.search(r"10\.\d{4,9}/\S+", r["reference"]) or
                    not re.fullmatch(r"[2-9]|[1-9]\d+|Meso-8x", r["factor"]) or
                    re.search("candidate|putative|hypothes|tentative|候选|待核|假说",r["name"],re.I)):
                raise ValueError("Incomplete nuclear review: " + key)
            family = r["family"].strip()
            orders = [o.strip() for o in r.get("orders","").split("|") if o.strip()]
            names = [n.strip() for n in r["descendants"].split("|") if n.strip()]
            if sum(map(bool, (family,orders,names))) != 1:
                raise ValueError("Specify a verified family, orders or a full descendant list: " + key)
            if orders:
                selected = set(orders)
                if len(selected) != len(orders) or selected.difference(tree["order"]):
                    raise ValueError("Unknown or duplicate Kew order: " + key)
                names = [n for n,o in zip(tree["names"],tree["order"]) if o in selected]
            if family:
                names = [n for n,f in zip(tree["names"],tree["family"]) if f == family]
            event = dict(id=key, name=r["name"], factor=r["factor"], names=names, reason="", sources=links,
                         reference=r["reference"]+" "+r["figure"], ks=r["ks"], evidence=r["evidence"],
                         lineage=r["scope_basis"], **series_fields(r))
            if family:
                event["reviewed_family"] = family
            if orders:
                event["reviewed_orders"] = orders
            if r.get("taxa"):
                event["reviewed_taxa"] = r["taxa"]
            event.update(grade=grade, age=r.get("age",""), peaks=r.get("peaks",""),
                         decision=r["decision"], figure=r["figure"])
            check = locate(tree, dict(events={"global":[event]},current=None))[0]
            if check["reason"]:
                raise ValueError(key + ": " + check["reason"])
            # Migrate the matching pre-library overlay once so withdrawal also removes its marker.
            for legacy in db["projects"].get("initial", [])[:]:
                if all(legacy[k] == event[k] for k in ("id","name","factor","names","reference")):
                    db["projects"]["initial"].remove(legacy)
            review["event"] = event
        db["reviews"][key] = review
    links = [s for r in db["reviews"].values() for s in r["links"]]
    if len(links) != len(set(links)):
        raise ValueError("A source ID has two different review owners")


def export(db, folder):
    folder.mkdir(parents=True, exist_ok=True)
    def write(name, columns, rows):
        with (folder/name).open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t")
            writer.writerow(columns.split())
            writer.writerows(rows)
    links = {s:k for k,r in db["reviews"].items() for s in r["links"]}
    leads, samples = [], []
    for k,r in sorted(db["sources"].items()):
        orders = sorted({s[1] for s in r["samples"] if s[1]})
        review = links.get(k,"")
        leads.append([k, r["scope"],review,db["reviews"].get(review,{}).get("status","unreviewed"),
                      r["lineage"],"|".join(orders),len(r["samples"]),r["reference"],r.get("maps",""),r.get("prior","")])
        samples.extend([k,*s] for s in r["samples"])
    write("sources.tsv","source_id scope review_id status reported_lineage sample_orders n reference maps prior",leads)
    write("samples.tsv","source_id sample order scope reported_Ks sample_code_or_age_90HPD", samples)
    write("files.tsv","file sha256 url",([k,v["sha256"],v["url"]] for k,v in db["files"].items()))
    write("literature.tsv","doi_or_id year title url",([k,r["year"],r["title"],r["url"]] for k,r in db["papers"].items()))
    write("searches.tsv","taxa date query hits",([k,r["date"],r["query"],r["hits"]] for k,r in db["searches"].items()))
    fields = "id status source_ids name factor family descendants nuclear_review evidence reference figure scope_basis ks decision orders series sequence taxa grade age peaks"
    write("reviews.tsv",fields,([r["status"] if f == "status" else r["record"].get(f,"") for f in fields.split()]
                                for r in db["reviews"].values()))
    write("projects.tsv","project id name factor descendants reason reference",
          ([Path(k).parent.name or k,e["id"],e["name"],e["factor"],"|".join(e["names"]),e["reason"],e["reference"]]
           for k,events in db["projects"].items() for e in events))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sync = parser.add_mutually_exclusive_group()
    sync.add_argument("--sync",action="store_true",help="Fetch public source tables")
    sync.add_argument("--source-dir",type=Path,help="Import previously downloaded tables")
    parser.add_argument("--literature",help="Comma-separated scientific names for Europe PMC")
    parser.add_argument("--since",type=date.fromisoformat)
    parser.add_argument("--reviews",type=Path)
    parser.add_argument("--project",type=Path,help="Archive audited species.tsv without opening a tree")
    parser.add_argument("--export",type=Path)
    args = parser.parse_args()
    if not (args.sync or args.source_dir or args.literature or args.reviews or args.project):
        with kb.index_lock():
            if not kb.LIBRARY.exists():
                parser.error("No event library yet. Initialize with --sync or --source-dir.")
            db = kb.library({})
            if args.export:
                export(db, args.export)
            print(f"{kb.LIBRARY} | {len(db['sources'])} sources | {len(db['reviews'])} reviews | {len(db['papers'])} papers")
        return
    today = date.today()
    incoming = sources(args.source_dir) if args.sync or args.source_dir else None
    if args.literature:
        terms = sorted(set(t.strip() for t in args.literature.split(",")))
        group = ",".join(terms)
        last = kb.library({})["searches"].get(group,{}).get("date")
        start = args.since or (date.fromisoformat(last)-timedelta(days=7) if last else today-timedelta(days=1826))
        if start > today:
            parser.error("Search start is in the future")
        query, papers = literature(terms, start, today)
    with kb.index_lock():
        viewer, tree, record = kb.load_viewer() if kb.INDEX.exists() else (None,None,{})
        db = kb.library(record)
        if incoming:
            records, manifest, raw = incoming
            old = db["sources"]
            if old.keys() - records.keys():
                raise ValueError("Public records disappeared. Compare releases before replacing the library.")
            changed = {k for k in old if json.dumps(old[k],sort_keys=True) != json.dumps(records[k],sort_keys=True)}
            for review in db["reviews"].values():
                if changed.intersection(review["links"]):
                    review["status"] = "recheck"
            folder = kb.LIBRARY.parent / "sources"
            folder.mkdir(parents=True,exist_ok=True)
            for name, data in raw.items():
                kb.replace_file(folder/name,data)
            db.update(sources=records, files=manifest)
            print(f"Sources: +{len(records)-len(old)}, changed {len(changed)}")
        if args.literature:
            print(f"Literature: {len(papers)} hits, {len(papers.keys()-db['papers'].keys())} new")
            db["papers"].update(papers)
            db["searches"][group] = dict(date=str(today),query=query,hits=len(papers))
        if args.reviews:
            import_reviews(db, args.reviews, tree)
        if args.project:
            rows = read_rows(args.project)
            if not rows or not (args.project.parent/"event_audit.tsv").is_file():
                raise ValueError("Expected an audited species.tsv project")
            matches = [(r["id"],r["scientific_name"].replace("_"," ").strip(),"") for r in rows]
            db["projects"][os.path.normcase(str(args.project.resolve()))] = project_events(args.project.parent,matches)
        if viewer:
            kb.refresh(viewer, tree, record, db)
            print("Placed:", sum(e["node"] is not None for e in tree["events"]), viewer)
        else:
            kb.save_library(db)
        if args.export:
            export(db,args.export)
        print(f"{kb.LIBRARY} | {len(db['sources'])} sources | {len(db['reviews'])} reviews | {len(db['papers'])} papers")


if __name__ == "__main__":
    main()
