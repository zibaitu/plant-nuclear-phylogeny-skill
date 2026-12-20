import csv,sys,pathlib,xml.etree.ElementTree as ET
import hashlib, json
import pymupdf
if len(sys.argv) < 4 or sys.argv[3] != "project":
 sys.exit("Use check.py for project trees and check_kew.py for Kew trees.")
d=pathlib.Path(sys.argv[1])
base=d/(sys.argv[2]+"_"+sys.argv[3])
if not __debug__:
 sys.exit("Run check.py without Python optimization to enable validation.")
manifest=d/"project_render.tsv"
state=d/"project_state.json"
if not sys.argv[2].endswith("_DRAFT") and sys.argv[2]!="Demo":
 from project import INPUTS
 if not manifest.is_file():
  sys.exit("Missing render manifest. Rerun project.py before checking this result.")
 if state.exists():
  run=json.loads(state.read_text(encoding="utf-8"))
  if run["status"] not in ("review","complete","partial") or base.name+".svg" not in run["outputs"]:
   sys.exit("No current verified render. Resume project.py.")
  if run["checks"].get(manifest.name)!=hashlib.sha256(manifest.read_bytes()).hexdigest():
   sys.exit("Render manifest changed. Resume project.py.")
 lines=manifest.read_text(encoding="utf-8-sig").splitlines()
 expected_files=set(INPUTS+["event_audit.tsv",base.name+".pdf",base.name+".svg"])
 if {line.split("\t")[0] for line in lines}!=expected_files:
  sys.exit("No matching current render. Rerun the project.")
 for line in lines:
  name,expected=line.split("\t")
  if pathlib.Path(name).name!=name:sys.exit("Invalid manifest")
  file=d/name
  actual=hashlib.md5(file.read_bytes(),usedforsecurity=False).hexdigest() if file.is_file() else "-"
  if actual!=expected:sys.exit("Stale render. Changed file: "+name)
def rows(f):
 with (d/f).open(encoding="utf-8-sig") as h:return list(csv.DictReader(h,delimiter="\t"))
s=rows("species.tsv")
texts=[e for e in ET.parse(str(base)+".svg").iter() if e.tag.endswith("}text")]
pdf=pymupdf.open(str(base)+".pdf")
page=pdf[0]
assert all(page.rect.contains(w[:4]) for w in page.get_text("words"))
ref=pathlib.Path(__file__).parent/"templates"/sys.argv[2]/"svg.sha256"
if ref.exists() and hashlib.sha256(pathlib.Path(str(base)+".svg").read_bytes()).hexdigest()==ref.read_text().strip():
 print(base,"exact reference SVG")
 sys.exit(0)
for r in s:
 name=r["scientific_name"]
 match=[e for e in texts if e.text==name]
 assert len(match)==1,name
 line=[e.text for e in texts if abs(float(e.get("y"))-float(match[0].get("y")))<0.8]
 assert [v.replace(",","") for v in line[line.index(name)+1:]]==[r[key] for key in ("id","syntenic_blocks","syntenic_genes","ploidy_display")],line
pending=set()
if sys.argv[2].endswith("_CONFIRMED_EVENTS"):
 pending={r["event_id"] for r in rows("event_audit.tsv") if r["status"]=="pending"}
for r in rows("events.tsv"):
 labels=sum((e.text or "").split(" ·")[0]==r["event_id"] for e in texts)
 assert labels==(0 if r["event_id"] in pending else 1),r["event_id"]
assert "WGDI self-comparison" in page.get_text()
print(base,"OK",len(s))
