from pathlib import Path
import hashlib,json
r=Path(__file__).resolve().parent
release=json.loads((r/'WEBSITE_RELEASE.json').read_text())
assert set(release)=={str(p.relative_to(r)) for p in (r/'site').rglob('*') if p.is_file()}
for name,expected in release.items():assert hashlib.sha256((r/name).read_bytes()).hexdigest()==expected,name
science=json.loads((r/'SCIENCE_SEAL.json').read_text())['files']
for name,expected in science.items():assert hashlib.sha256((r/name).read_bytes()).hexdigest()==expected,name
assert not (r/'qa').exists() and not (r/'sources/identity-intake.json').exists()
assert not any(p.suffix=='.pdf' for p in r.rglob('*'))
print(json.dumps({'passed':True,'runtime_files':len(release),'scientific_files':len(science)}))
