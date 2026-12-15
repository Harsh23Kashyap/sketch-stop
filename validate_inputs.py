"""Independently rebuild corpus integers from the original archive, without generator imports."""
from pathlib import Path
from decimal import Decimal
import argparse,gzip,hashlib,io,json,subprocess,tempfile,urllib.request,zipfile
import numpy as np

p=argparse.ArgumentParser()
p.add_argument('--archive',type=Path)
p.add_argument('--download-source',action='store_true')
p.add_argument('--regenerate-projections',action='store_true')
args=p.parse_args()
r=Path(__file__).resolve().parent
manifest=json.loads((r/'inputs/manifest.json').read_text())
sha=lambda data:hashlib.sha256(data).hexdigest()
def load(item):
 packed=(r/'inputs'/item['path']).read_bytes();assert sha(packed)==item['compressed_sha256']
 raw=gzip.decompress(packed);assert sha(raw)==item['npy_sha256']
 array=np.load(io.BytesIO(raw),allow_pickle=False)
 assert list(array.shape)==item['shape'] and array.dtype.str==item['dtype']
 return array
if args.download_source:
 archive=urllib.request.urlopen('https://archive.ics.uci.edu/static/public/54/isolet.zip',timeout=45).read()
else:
 archive=(args.archive or r/'sources/isolet.zip').read_bytes()
assert sha(archive)==manifest['source_archive_sha256'],'Original archive differs'
z=zipfile.ZipFile(io.BytesIO(archive))
rows={}
for role,source,expected in [('gallery','isolet1+2+3+4.data.Z',6238),('queries','isolet5.data.Z',1559)]:
 item=manifest['arrays'][role];array=load(item)
 assert array.shape==(expected,617) and array.dtype.str=='<i2'
 raw=subprocess.run(['gzip','-dc'],input=z.read(source),stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True).stdout
 assert sha(raw)==item['source_decompressed_sha256']
 count=0;largest=0
 for line in io.StringIO(raw.decode('ascii')):
  fields=line.strip().split(',');assert len(fields)==618
  target=Decimal(fields[-1].strip());assert target==int(target) and 1<=target<=26
  reconstructed=[]
  for token in fields[:-1]:
   number=Decimal(token.strip());assert number.is_finite() and -1<=number<=1
   scaled=number*10000;assert scaled==int(scaled)
   reconstructed.append(int(scaled));largest=max(largest,abs(int(scaled)))
  assert np.array_equal(array[count],np.asarray(reconstructed,dtype='<i2')),(role,count)
  count+=1
 assert count==expected
 bound=617*largest*largest;assert bound<2**63
 norms=np.einsum('ij,ij->i',array.astype(np.int64),array.astype(np.int64),optimize=False)
 assert int(np.count_nonzero(norms==0))==item['zero_norm_rows']
 rows[role]={'rows':count,'columns':617,'all_original_features_exact':True,'zero_norm_rows':item['zero_norm_rows'],'actual_integer_sum_bound':bound}
assert [x['seed'] for x in manifest['projections']]==list(range(2026121501,2026121509))
for item in manifest['projections']:
 matrix=load(item);assert matrix.shape==(617,512) and matrix.dtype.str=='<f8' and np.isfinite(matrix).all()
 if args.regenerate_projections:
  generated=np.random.Generator(np.random.PCG64(item['seed'])).standard_normal((617,512),dtype=np.float64)
  assert np.array_equal(matrix,generated),'Local generator repeat differs; preserve frozen matrices'
assert manifest['targets_retained'] is False
assert manifest['distinct_pairs']==6238*1559
print(json.dumps({'passed':True,'independent_decimal_source_reconstruction':rows,'frozen_projection_matrices_checked':8,
                  'local_projection_generator_repeat':args.regenerate_projections,'no_cosine_labels_or_sketch_outcomes_evaluated':True}))
