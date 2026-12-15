"""Compare complete scientific evidence; elapsed time is excluded."""
from pathlib import Path
import gzip,hashlib,json,sys
if len(sys.argv)!=3:raise SystemExit('Usage: python compare_repeat.py ORIGINAL REPEAT')
a,b=map(Path,sys.argv[1:]);checks=[]
for root in [a,b]:
 assert json.loads((root/'terminal.json').read_text())['complete']
 assert json.loads((root/'independent-validation.json').read_text())['passed']
paths=['truth.npy.gz','started.json','terminal.json','output-manifest.json']
manifest=json.loads((a/'output-manifest.json').read_text())
for si in manifest['seeds']:
 base=a/si['path'];receipt=json.loads((base/'evidence.json').read_text())
 paths.append(f"{si['path']}/evidence.json")
 paths.extend(f"{si['path']}/{item['path']}" for item in receipt['files'].values())
for name in paths:
 left=(a/name).read_bytes();right=(b/name).read_bytes()
 assert left==right,name
 checks.append({'path':name,'sha256':hashlib.sha256(left).hexdigest(),'bytes':len(left)})
print(json.dumps({'passed':True,'scientific_files':len(checks),'files':checks,'excluded':['runtime.json','per-seed runtime.json','independent checker receipts with reduction-specific exception counts']},indent=2))
