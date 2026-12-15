"""Post-run portability observation; generated values never enter the experiment."""
from pathlib import Path
import gzip,hashlib,io,json,platform
import numpy as np
r=Path(__file__).resolve().parent
manifest=json.loads((r/'inputs/manifest.json').read_text());rows=[]
for item in manifest['projections']:
 compressed=(r/'inputs'/item['path']).read_bytes()
 assert hashlib.sha256(compressed).hexdigest()==item['compressed_sha256']
 raw=gzip.decompress(compressed);assert hashlib.sha256(raw).hexdigest()==item['npy_sha256']
 original=np.load(io.BytesIO(raw),allow_pickle=False)
 generated=np.random.Generator(np.random.PCG64(item['seed'])).standard_normal((617,512),dtype=np.float64)
 assert original.shape==generated.shape and np.isfinite(generated).all()
 different=original!=generated
 rows.append({'seed':item['seed'],'frozen_npy_sha256':item['npy_sha256'],
  'generated_float_bytes_sha256':hashlib.sha256(generated.astype('<f8').tobytes()).hexdigest(),
  'equal_elements':int(np.count_nonzero(~different)),'different_elements':int(np.count_nonzero(different)),
  'max_absolute_difference':float(np.max(np.abs(original-generated))),
  'all_generated_finite':True,'generated_values_used_for_scoring':False})
print(json.dumps({'observation_only':True,'python':platform.python_version(),'numpy':np.__version__,'machine':platform.machine(),'system':platform.system(),
 'exact_generator_repeat':all(row['different_elements']==0 for row in rows),'matrices':rows,
 'scope':'Post-run cross-platform synthesis diagnostic. All study runs load original pre-scoring frozen matrices, never these regenerated values. This report cannot relax frozen-input hashes or scientific repeat equality.'},indent=2))
