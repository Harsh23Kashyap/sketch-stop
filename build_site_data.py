"""Create complete lazy query evidence from a validated, sealed run."""
from pathlib import Path
import base64, gzip, hashlib, io, json
import numpy as np
ROOT=Path(__file__).resolve().parent
run=ROOT/'first-run';out=ROOT/'site/data'
assert json.loads((run/'independent-validation.json').read_text())['passed']
assert json.loads((ROOT/'analysis-with-paired/summary.json').read_text())['complete']
assert not out.exists(),'Refusing to replace an existing evidence projection'
out.mkdir(parents=True)
def pack(x):return json.dumps(x,separators=(',',':'),allow_nan=False).encode()
def save(path,obj,compressed=True):
 raw=pack(obj)+b'\n';body=gzip.compress(raw,compresslevel=6,mtime=0) if compressed else raw
 (out/path).write_bytes(body)
 return {'path':path,'sha256':hashlib.sha256(body).hexdigest(),'bytes':len(body),'decoded_sha256':hashlib.sha256(raw).hexdigest()}
def read(base,item):
 raw=gzip.decompress((base/item['path']).read_bytes());assert hashlib.sha256(raw).hexdigest()==item['npy_sha256']
 return np.load(io.BytesIO(raw),allow_pickle=False)
def b64(a):return base64.b64encode(a.tobytes(order='C')).decode()
source=json.loads((ROOT/'inputs/manifest.json').read_text());manifest=json.loads((run/'output-manifest.json').read_text())
gallery=read(ROOT/'inputs',source['arrays']['gallery']);queries=read(ROOT/'inputs',source['arrays']['queries'])
truth=read(run,manifest['truth'])
index={'schema':1,'queries':1559,'gallery':6238,'features':617,'seeds':[s['seed'] for s in manifest['seeds']],
 'thresholds':['cos_4_5','cos_9_10'],'looks':[32,64,128,256,512],'summary':save('summary.json',json.loads((ROOT/'analysis-with-paired/summary.json').read_text()),False),
 'query_chunks':[],'gallery_chunks':[],'query_index':[],'seed_chunks':[],'source':{'dataset':'ISOLET','authors':'Ron Cole and Mark Fanty','doi':'10.24432/C51G69','license':'CC BY 4.0','url':'https://archive.ics.uci.edu/dataset/54/isolet'},
 'inputs_sha256':hashlib.sha256((ROOT/'INPUT_FREEZE.json').read_bytes()).hexdigest(),
 'scope':'All saved feature pairs; target letter labels excluded. Coordinates have no documented physical ordering.'}
for start in range(0,6238,64):index['gallery_chunks'].append(save(f'gallery-{start//64:03}.json.gz',{'start':start,'rows':gallery[start:start+64].tolist()}))
# Sixteen queries per shard keep the full corpus practical without sampling.
query_metrics={q:[] for q in range(1559)}
for si in manifest['seeds']:
 base=run/si['path'];e=json.loads((base/'evidence.json').read_text());counts=read(base,e['files']['prefix-counts'])
 records=[json.loads(l) for l in gzip.decompress((base/'queries.jsonl.gz').read_bytes()).splitlines()]
 selected={(r['query'],r['threshold'],r['arm']):r for r in records}
 chunks=[];pending=[]
 for q in range(1559):
  rows=[selected[(q,t,a)] for t in index['thresholds'] for a in ['exact','point_64','point_128','point_256','point_512','fixed_confidence_64','fixed_confidence_128','fixed_confidence_256','fixed_confidence_512','adaptive_confidence']]
  pending.append({'query':q,'seed':si['seed'],'prefix_deltas_u8_u8_u8_u8_u16le':b64(np.concatenate([counts[:1,q].astype('u1').ravel(),np.diff(counts[:,q].astype(np.int32),axis=0)[:3].astype('u1').ravel(),np.diff(counts[:,q].astype(np.int32),axis=0)[3].astype('<u2').view('u1').ravel()])),'records':rows})
  if len(pending)==16 or q==1558:
   chunks.append(save(f'queries-{q//16:03}-s-{si["seed"]}.json.gz',pending));pending=[]
  for t in index['thresholds']:
   c=selected[(q,t,'adaptive_confidence')];b=selected[(q,t,'fixed_confidence_512')]
   query_metrics[q].append({'threshold':t,'seed':si['seed'],'mean_bits':c['examined_bits']/6238,
    'exact_fallbacks':c['exact_comparisons'],'extra_fallbacks':c['exact_comparisons']-b['exact_comparisons'],
    'false_approvals':c['fp'],'false_rejections':c['fn']})
 index['seed_chunks'].append({'seed':si['seed'],'queries':chunks})
 del counts,records,selected
pending=[]
for q in range(1559):
 pending.append({'query':q,'features':queries[q].tolist(),'truth_bits_u8':b64(truth[:,q]),'metrics':query_metrics[q]})
 if len(pending)==16 or q==1558:
  index['query_chunks'].append(save(f'queries-{q//16:03}.json.gz',pending));pending=[]
 index['query_index'].append({'query':q,'mean_bits':sum(r['mean_bits'] for r in query_metrics[q])/16,
  'extra_fallbacks':sum(r['extra_fallbacks'] for r in query_metrics[q]),
  'errors':sum(r['false_approvals']+r['false_rejections'] for r in query_metrics[q])})
body=pack(index)+b'\n';(out/'index.json').write_bytes(body)
(ROOT/'site/data-hash.txt').write_text(hashlib.sha256(body).hexdigest()+'\n')
print(json.dumps({'queries':1559,'seed_query_files':len(index['seed_chunks'])*len(index['seed_chunks'][0]['queries']),'gallery_chunks':len(index['gallery_chunks']),
 'runtime_data_bytes':sum(p.stat().st_size for p in out.iterdir()),'index_sha256':hashlib.sha256(body).hexdigest()}))
