"""Project evidence is separate from Kew topology. Match on the unfiltered tree."""

import csv
import re
from collections import Counter, defaultdict


def series_fields(row):
    series = (row.get("series") or "").strip()
    position = (row.get("sequence") or "").strip()
    if not series and not position:
        return {}
    if not series or not re.fullmatch(r"\?|[1-9]\d*", position):
        raise ValueError("For a reviewed series supply positive sequence numbers or ?")
    return dict(series=series, sequence=position)


def read_rows(path):
    if not path.is_file():
        return []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def complete_taxa(tree, scope, names):
    # An explicit review of entire genera or families may include unnamed tips.
    kind, _, labels = scope.partition("=")
    taxa = labels.split("|")
    if kind not in ("genus", "family") or not all(taxa) or len(set(taxa)) != len(taxa):
        return False
    groups = tree["family"] if kind == "family" else [n.split()[0] for n in tree["names"]]
    return set(taxa) <= set(groups) and set(names) == {
        n for n, group in zip(tree["names"], groups) if group in taxa
    }


def event_factor(row):
    explicit = (row.get("multiplication_factor") or "").strip()
    history = (row.get("polyploidy_history") or "").strip()
    if history:
        return history if history == "Meso-8x" and not explicit else ""
    if explicit:
        return explicit if re.fullmatch(r"[2-9]|[1-9]\d+", explicit) else ""
    patterns = {"2": r"\b(WGD|whole[- ]genome duplication)\b", "3": r"\b(WGT|triplication)\b",
                "5": r"\b(quintuplication|pentaplication)\b|\bWGDE\s*[×x]\s*5\b"}
    matches = [k for k, pat in patterns.items() if re.search(pat, row["event"], re.I)]
    return matches[0] if len(matches) == 1 else ""


def project_events(folder, matches):
    rows = read_rows(folder / "events.tsv")
    audits = read_rows(folder / "event_audit.tsv")
    evidence = read_rows(folder / "evidence.tsv")
    names = {i: name for i, name, _ in matches}
    ids = Counter(i for i, _, _ in matches)
    events = []
    for row in rows:
        key = row["event_id"]
        audit = [a for a in audits if a["event_id"] == key]
        source = [a for a in evidence if a["key"] == key]
        targets = [i.strip() for i in row["descendant_ids"].split(",")]
        factor = event_factor(row)
        reason = ""
        if len(audit) != 1 or audit[0]["status"] != "passed" or not row["reference"].strip() or any(
                audit[0][k] != row[k] for k in ("event", "reference")):
            reason = "未通过对应项目事件审查"
        elif len(source) != 1 or not all(source[0][k].strip() for k in ("refs", "figure", "decision")):
            reason = "缺少核查记录或图号"
        elif re.search(r"candidate|putative|tentative|hypothes|候选|待核|暂定|假说",
                       row["event"] + " " + source[0]["decision"], re.I):
            reason = "候选或未定事件"
        elif "@root" in targets:
            reason = "项目根外事件无法直接定位"
        elif any(ids[i] != 1 for i in targets):
            reason = "后代 ID 缺失或重复"
        elif not factor:
            reason = "无明确倍数或多倍化历史"
        events.append(dict(id=key, name=row["event"], factor=factor,
                           names=[names.get(i, i) for i in targets], reason=reason,
                           ks=row.get("literature_ks", ""), reference=row["reference"],
                           evidence=row["evidence"], **series_fields(row)))
    return events


def locate(tree, record):
    """Only exact descendant sets qualify, including after re-registering a viewer."""
    positions = {name: i for i, name in enumerate(tree["names"])}
    parents = dict(zip(tree["child"], tree["parent"]))
    sizes = [1] * len(tree["names"]) + [0] * (len(tree["angle"]) - len(tree["names"]))
    for child, parent in reversed(list(parents.items())):
        sizes[parent] += sizes[child]

    def path(node):
        while node in parents:
            yield node
            node = parents[node]
        yield node

    def branch(event):
        if event["reason"]:
            return None, event["reason"]
        names = event["names"]
        # A reviewed higher clade includes unresolved Kew tips by classification,
        # never by matching an unidentified project specimen to "Genus sp.".
        family = event.get("reviewed_family")
        if family and set(names) != {n for n, f in zip(tree["names"], tree["family"]) if f == family}:
            return None, "科级取样有变，需重新核对谱系范围"
        orders = set(event.get("reviewed_orders", []))
        if orders and (orders.difference(tree["order"]) or
                       set(names) != {n for n,o in zip(tree["names"], tree["order"]) if o in orders}):
            return None, "目级取样有变，需重新核对谱系范围"
        scope = event.get("reviewed_taxa")
        if scope and (family or orders or not complete_taxa(tree, scope, names)):
            return None, "已核定属或科的完整后代发生变化，需复核"
        missing = [n for n in names if n not in positions or
                   (not family and not orders and not scope and n.endswith(" sp."))]
        if missing:
            return None, "Kew 缺少 " + ", ".join(missing)
        if not names or len(set(names)) != len(names):
            return None, "后代物种缺失或重名"
        tips = [positions[n] for n in names]
        lineage = list(path(tips[0]))
        common = set(lineage)
        for tip in tips[1:]:
            common.intersection_update(path(tip))
        node = next(n for n in lineage if n in common)
        if node not in parents or sizes[node] != len(tips):
            return None, "无独立入枝或共同祖先包含证据范围外物种"
        return node, ""

    results = []
    seen = {}
    for project, events in record.get("events", {}).items():
        for event in events:
            node, reason = branch(event)
            identity = (node, event["name"], event["factor"], event["reference"], event["ks"],
                        event["evidence"], event.get("series"), event.get("sequence"))
            current = project == record["current"]
            if node is not None and identity in seen and seen[identity][0] != project:
                if current:
                    existing = seen[identity][1]
                    existing.update(current=True)
                    if not existing.get("public"):
                        existing.update(id=event["id"])
                    else:
                        existing["project_id"] = event["id"]
                continue
            result = dict(event, node=node, reason=reason, current=current)
            seen[identity] = (project, result)
            results.append(result)
    by_branch = defaultdict(list)
    for event in results:
        if event["node"] is not None:
            by_branch[event["node"]].append(event)
    for group in by_branch.values():
        if len(group) < 2:
            continue
        series = {e.get("series") for e in group}
        positions = {e.get("sequence") for e in group}
        parallel = positions == {"?"}
        if (None in series or len(series) != 1 or len({e["id"] for e in group}) != len(group)
                or not parallel and (None in positions or "?" in positions or len(positions) != len(group))):
            for e in group:
                e.update(node=None, reason="同枝多条记录，需核实事件关系")
            continue
        for slot, e in enumerate(sorted(group, key=lambda e: e["id"] if parallel else int(e["sequence"]))):
            e.update(slot=slot, total=len(group), parallel=parallel)
    return results


def export_events(path, events):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t")
        writer.writerow(["event_id", "event", "factor", "status", "reason", "descendants",
                         "evidence", "literature_ks", "reference", "series", "sequence"])
        for e in events:
            scope = ("orders=" + "|".join(e["reviewed_orders"]) + f" ({len(e['names'])})"
                     if e.get("reviewed_orders") else ", ".join(e["names"]))
            writer.writerow([e["id"], e["name"], e["factor"], "unplaced" if e["reason"] else "placed",
                             e["reason"], scope, e["evidence"], e["ks"], e["reference"],
                             e.get("series",""),e.get("sequence","")])
