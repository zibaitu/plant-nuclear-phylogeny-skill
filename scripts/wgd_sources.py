"""Read public evidence as leads only. Sample lists are never Kew descendant sets."""
import csv
import gzip
import hashlib
import io
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from zipfile import ZipFile


NATURE = "https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-019-1693-2/MediaObjects/41586_2019_1693_MOESM{}_ESM.xlsx"
PGDD = "https://plantgenome.uga.edu/phylowgd-app/data/"
TABLES = {
    "3.xlsx": "f884322ba5861aa4c51a6e58e40ccb92ef38dd32c03be8f0f29c18adce177335",
    "1kp.xlsx": "bd0f06fd0322cb920d0b99a2fcb3b5401ebe24567c71e1234e63c79bf507bf43",
    "5.xlsx": "da72982323a3e39c4f9088290cf33d8e8e562394c23bb4351c2d29e769c47bc4",
}
URLS = {name: NATURE.format(i) for i, name in enumerate(TABLES, 3)}
URLS.update({f: PGDD + f for f in ("wgd_dates_maintree.tsv.gz", "species_taxonomy.tsv")})


def sheet(data):
    # Only the three pinned 1KP sheets. Read selected text cells without Excel date conversion.
    with ZipFile(io.BytesIO(data)) as z:
        strings = ["".join(t.text or "" for t in si.iterfind(".//{*}t")).strip()
                   for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        for row in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).iterfind(".//{*}row"):
            values = defaultdict(str)
            for cell in row:
                value = cell.findtext("{*}v")
                if value:
                    values[cell.get("r").rstrip("0123456789")] = strings[int(value)] if cell.get("t") == "s" else value
            if values["B"] and row.get("r") != "1":
                yield values


def onekp(files):
    taxonomy = {r["B"]:r for r in sheet(files["3.xlsx"])}
    samples = defaultdict(list)
    for r in sheet(files["5.xlsx"]):
        tax = taxonomy.get(r["B"])
        group = "unknown" if not tax else "angiosperm" if tax["O"] == "Magnoliophyta" else "outside"
        order = next((v for k,v in tax.items() if k >= "P" and v.endswith("ales")), "") if tax else ""
        for col, peak in (("G","E"), ("J","H"), ("M","K")):
            if r[col]:
                samples[r[col]].append((r["C"], order, group, r[peak], r["B"]))
    result = {}
    for row in sheet(files["1kp.xlsx"]):
        code = row["B"]
        observations = samples[code]
        groups = {s[2] for s in observations}
        scope = "angiosperm" if groups == {"angiosperm"} else "outside" if groups == {"outside"} else "check"
        result["1KP:"+code] = dict(scope=scope, lineage="", samples=observations,
                                    reference="10.1038/s41586-019-1693-2 Table S2 #" + str(int(float(row["A"]))),
                                    maps=row["E"], prior=row["F"])
    if len(result) != 244 or any(not r["samples"] for r in result.values()):
        raise ValueError("1KP tables do not agree")
    return result


def pgdd(files):
    def rows(name):
        raw = files[name]
        if raw.startswith(b"\x1f\x8b"):
            raw = gzip.decompress(raw)
        return csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), delimiter="\t")

    orders = {r["Latin Name"]:r["Order"] for r in rows("species_taxonomy.tsv")}
    result = {}
    for row in rows("wgd_dates_maintree.tsv.gz"):
        key = "PGDD:" + row["WGD ID"].strip()
        name = row["Species"]
        lineage = " ".join(row["Phylogenetic location"].split())
        e = result.setdefault(key, dict(scope="angiosperm", lineage=lineage,
                                        samples=[], reference="https://plantgenome.uga.edu/phylowgd"))
        if not key[5:] or name not in orders or lineage != e["lineage"]:
            raise ValueError("Inconsistent PGDD record: "+key)
        e["samples"].append((name.replace("_"," "), orders[name], "angiosperm", row["KS peak"], row["90% HPD"]))
    if len(result) < 132:
        raise ValueError("Incomplete PhyloWGD release")
    return result


def sources(folder):
    files, manifest = {}, {}
    for name, url in URLS.items():
        if folder:
            data = (folder / name).read_bytes()
        else:
            import requests
            response = requests.get(url, timeout=45)
            response.raise_for_status()
            data = response.content
        digest = hashlib.sha256(data).hexdigest()
        if name in TABLES and digest != TABLES[name]:
            raise ValueError("Changed 1KP workbook, review before importing: "+name)
        manifest[name] = dict(url=url, sha256=digest)
        files[name] = data
    return {**onekp(files), **pgdd(files)}, manifest, files


def literature(terms, start, end):
    import requests
    if not all(re.fullmatch(r"[A-Za-z][A-Za-z -]*", t) for t in terms):
        raise ValueError("Use published Latin taxon names")
    taxa = " OR ".join('"'+t+'"' for t in terms)
    query = (f'TITLE_ABS:({taxa}) AND TITLE_ABS:("whole genome duplication" OR "whole genome triplication" '
             f'OR WGD OR WGT OR polyploidization) AND CREATION_DATE:[{start} TO {end}]')
    url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
    cursor, found = "*", {}
    for page in range(100):
        params = dict(query=query, format="json", pageSize=100)
        if page:
            params["cursorMark"] = cursor
        response = requests.get(url, params=params, timeout=45)
        response.raise_for_status()
        data = response.json()
        rows = data["resultList"]["result"]
        for r in rows:
            key = (r.get("doi") or r["source"]+":"+r["id"]).lower()
            found[key] = dict(title=r.get("title",""), year=r.get("pubYear",""),
                              url=f"https://europepmc.org/article/{r['source']}/{r['id']}")
        if (page+1)*100 >= data["hitCount"]:
            return query, found
        if not rows or not data.get("nextCursorMark") or data["nextCursorMark"] == cursor:
            break
        cursor = data["nextCursorMark"]
    raise ValueError("Incomplete Europe PMC search. Narrow the taxon or date range.")
