"""Read the immutable, versioned public release separately from the user's library."""
import hashlib
import json
import zipfile
from pathlib import Path

from kew_events import complete_taxa, locate, read_rows, series_fields

DB = Path(__file__).resolve().parent.parent / "database"


def version():
    v = json.loads((DB / "version.json").read_text(encoding="utf-8"))
    if v["kew"] != "4.0":
        raise ValueError("This renderer requires the Kew 4.0 topology")
    return v


def checked(name):
    path = DB / name
    if hashlib.sha256(path.read_bytes()).hexdigest() != version()["sha256"][name]:
        raise ValueError("Public release checksum mismatch: " + name)
    return path


def base_tree():
    with zipfile.ZipFile(checked("kew/base.zip")) as archive:
        return json.loads(archive.read("species.json"))


def public_events(tree):
    events = {}
    for r in read_rows(checked("events.tsv")):
        key = r["id"]
        if key in events or r["status"] != "confirmed" or r["nuclear_review"] != "passed":
            raise ValueError("Invalid public event: " + key)
        family = r["family"]
        orders = set(filter(None, r["orders"].split("|")))
        if family:
            names = [n for n,f in zip(tree["names"],tree["family"]) if f == family]
        elif orders:
            names = [n for n,o in zip(tree["names"],tree["order"]) if o in orders]
        else:
            names = r["descendants"].split("|")
        digest = hashlib.sha256("\n".join(sorted(names)).encode()).hexdigest()
        if not names or digest != r["tips_sha256"]:
            raise ValueError("Changed scope, recheck public event " + key)
        event = dict(id=key,name=r["name"],names=names,ks=r["ks"],factor=r["factor"],
                     evidence=r["evidence"],reference=r["reference"]+" "+r["figure"],
                     lineage=r["scope_basis"],sources=list(filter(None,r["source_ids"].split("|"))),
                     reason="",public=True,**series_fields(r))
        if family:
            event["reviewed_family"] = family
        if orders:
            event["reviewed_orders"] = sorted(orders)
        if r.get("taxa"):
            if family or orders or not complete_taxa(tree, r["taxa"], names):
                raise ValueError("Changed public clade: " + key)
            event["reviewed_taxa"] = r["taxa"]
        if r["grade"] not in ("A", "B"):
            raise ValueError("Unreviewed public grade: " + key)
        event.update(grade=r["grade"], age=r["age"], peaks=r["peaks"],
                     decision=r["decision"], figure=r["figure"])
        events[key] = event
    return events


def combined(tree, db, current):
    public = public_events(tree)
    local = []
    for key,review in db["reviews"].items():
        if review["status"] != "confirmed":
            public.pop(key,None)
            continue
        e = review["event"]
        baseline = public.get(key)
        if baseline is None:
            local.append(e)
        elif (set(e["names"]) != set(baseline["names"]) or
              any(e.get(k) != baseline.get(k) for k in ("factor","series","sequence"))):
            reason = "本地与公共事件范围、倍数或顺序不同，需复核"
            baseline["reason"] = reason
            local.append(dict(e,reason=reason))
    groups = {"public": list(public.values()), "global": local, **db["projects"]}
    return locate(tree, dict(events=groups,current=current))
