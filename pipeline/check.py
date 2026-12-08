import csv,sys,pathlib,xml.etree.ElementTree as ET
import pymupdf
d=pathlib.Path(sys.argv[1])
base=d/(sys.argv[2]+"_"+sys.argv[3])
def rows(f):
 with (d/f).open(encoding="utf-8-sig") as h:return list(csv.DictReader(h,delimiter="\t"))
s=rows("species.tsv")
texts=[e for e in ET.parse(str(base)+".svg").iter() if e.tag.endswith("}text")]
pdf=pymupdf.open(str(base)+".pdf")
page=pdf[0]
assert all(page.rect.contains(w[:4]) for w in page.get_text("words"))
for r in s:
 name=r["scientific_name"]
 match=[e for e in texts if e.text==name]
 assert len(match)==1,name
 line=[e.text for e in texts if abs(float(e.get("y"))-float(match[0].get("y")))<0.8]
 if sys.argv[3]=="project":
  assert [v.replace(",","") for v in line[line.index(name)+1:]]==[r[key] for key in ("id","syntenic_blocks","syntenic_genes","ploidy_display")],line
pending=set()
if sys.argv[2].endswith("_CONFIRMED_EVENTS"):
 pending={r["event_id"] for r in rows("event_audit.tsv") if r["status"]=="pending"}
for r in rows("events.tsv"):
 labels=sum((e.text or "").split(" ·")[0]==r["event_id"] for e in texts)
 assert labels==(0 if r["event_id"] in pending else 1),r["event_id"]
assert ("WGDI self-comparison" in page.get_text())==(sys.argv[3]=="project")
print(base,"OK",len(s))
