"""Read every projected query prefix and feature back against scientific files."""
from pathlib import Path
import base64,gzip,hashlib,io,json
import numpy as np
r=Path(__file__).resolve().parent;out=r/'site/data';index=json.loads((out/'index.json').read_text())
assert hashlib.sha256((out/'index.json').read_bytes()).hexdigest()==(r/'site/data-hash.txt').read_text().strip()
assert index['queries']==1559 and index['gallery']==6238 and len(index['seed_chunks'])==8
m=json.loads((r/'first-run/output-manifest.json').read_text());source=json.loads((r/'inputs/manifest.json').read_text())
def arr(root,item):return np.load(io.BytesIO(gzip.decompress((root/item['path']).read_bytes())),allow_pickle=False)
def body(item,compressed=True):
 raw=(out/item['path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==item['sha256']
 raw=gzip.decompress(raw) if compressed else raw
 assert hashlib.sha256(raw).hexdigest()==item['decoded_sha256']
 return json.loads(raw)
assert body(index['summary'],False)==json.loads((r/'analysis-with-paired/summary.json').read_text())
gallery=arr(r/'inputs',source['arrays']['gallery']);queries=arr(r/'inputs',source['arrays']['queries']);truth=arr(r/'first-run',m['truth'])
seen=[]
for item in index['gallery_chunks']:
 d=body(item);start=d['start'];assert d['rows']==gallery[start:start+64].tolist();seen.extend(range(start,start+len(d['rows'])))
assert seen==list(range(6238))
seen=[]
for item in index['query_chunks']:
 for q in body(item):
  i=q['query'];seen.append(i);assert q['features']==queries[i].tolist();assert base64.b64decode(q['truth_bits_u8'])==truth[:,i].tobytes()
  assert len(q['metrics'])==16
assert seen==list(range(1559))
checked=0;record_count=0
for si,projected in zip(m['seeds'],index['seed_chunks']):
 assert si['seed']==projected['seed'];base=r/'first-run'/si['path'];ev=json.loads((base/'evidence.json').read_text());prefix=arr(base,ev['files']['prefix-counts'])
 rows=[json.loads(x) for x in gzip.decompress((base/'queries.jsonl.gz').read_bytes()).splitlines()]
 mapping={(x['query'],x['threshold'],x['arm']):x for x in rows};seen=[]
 for item in projected['queries']:
  for q in body(item):
   i=q['query'];seen.append(i);assert q['seed']==si['seed']
   raw=base64.b64decode(q['prefix_deltas_u8_u8_u8_u8_u16le']);deltas=np.frombuffer(raw[:4*6238],dtype='u1').reshape(4,6238).astype(np.uint16);last=np.frombuffer(raw[4*6238:],dtype='<u2')[None,:];rebuilt=np.cumsum(np.concatenate([deltas,last]),axis=0,dtype=np.uint16);assert np.array_equal(rebuilt,prefix[:,i]);checked+=prefix[:,i].size
   assert len(q['records'])==20
   for row in q['records']:assert row==mapping[(i,row['threshold'],row['arm'])];record_count+=1
 assert seen==list(range(1559))
print(json.dumps({'passed':True,'queries':1559,'gallery_rows':6238,'prefix_counts_checked':checked,'query_records_checked':record_count,'scope':'All projected arrays and records, not a sampled browser check.'}))
