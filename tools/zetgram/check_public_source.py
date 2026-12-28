import hashlib,json,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[2]
p=root/"docs/zetgram/public-source-index.json"
expected=json.loads(p.read_bytes())["blobs"]
skip={"docs/zetgram/public-source-index.json"}
actual={}
for row in subprocess.check_output(["git","ls-tree","-r","-z","HEAD"],cwd=root).split(bytes([0])):
    if not row: continue
    m,n=row.split(bytes([9]),1)
    mode,typ,oid=m.decode().split()
    name=n.decode()
    if name not in skip: actual[name]=[mode,oid]
if actual!=expected: raise SystemExit("Public source index mismatch")
if subprocess.check_output(["git","status","--porcelain","--untracked-files=no"],cwd=root).strip(): raise SystemExit("Dirty source")
print("Public source exact blob index PASS",len(actual))
