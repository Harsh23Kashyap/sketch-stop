"""Freeze all source vectors and prescribed projection matrices; no scoring."""
from pathlib import Path
import gzip,hashlib,io,json,re,sys
import numpy as np

ROOT=Path(__file__).resolve().parent
OUT=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'inputs'
OUT.mkdir()  # Never replace a previous input freeze.
assert np.__version__=='2.4.4',np.__version__
sha=lambda data:hashlib.sha256(data).hexdigest()
manifest={'schema':1,'generator_numpy':np.__version__,'source_scale':10000,
          'features':617,'targets_retained':False,'arrays':{},'projections':[],
          'source_archive_sha256':'fe2e0d45f1057d112e051d309070992fc178e7f6922cc7b4e8b2bd310303a053',
          'source_credit':'Cole, R. and Fanty, M. (1991), ISOLET, UCI, DOI10.24432/C51G69, CC BY4.0',
          'purpose':'Input generation only; no cosine labels or sketch decisions evaluated.'}
def save(name,array):
 stream=io.BytesIO();np.save(stream,array,allow_pickle=False);raw=stream.getvalue()
 payload=gzip.compress(raw,compresslevel=6,mtime=0)
 (OUT/name).write_bytes(payload)
 return {'path':name,'shape':list(array.shape),'dtype':array.dtype.str,
         'compressed_bytes':len(payload),'compressed_sha256':sha(payload),
         'npy_bytes':len(raw),'npy_sha256':sha(raw)}
try:
 for source,role,expected in [('train.data','gallery',6238),('test.data','queries',1559)]:
  data=np.empty((expected,617),dtype='<i2');count=0
  with (ROOT/'sources'/source).open() as stream:
   for line in stream:
    cells=[cell.strip() for cell in line.strip().rstrip('.').split(',')]
    assert len(cells)==618,(source,count,len(cells))
    target=int(cells[-1]);assert 1<=target<=26
    values=[]
    for token in cells[:-1]:
     match=re.fullmatch(r'(-?)(\d+)\.(\d{4})',token)
     assert match,(source,count,token)
     value=(int(match[2])*10000+int(match[3]))*(-1 if match[1] else 1)
     assert -10000<=value<=10000,(source,count,value)
     values.append(value)
    assert count<expected
    data[count]=values;count+=1
  assert count==expected,(source,count)
  bound=617*10000**2
  assert bound<np.iinfo(np.int64).max
  norms=np.sum(data.astype(np.int64)**2,axis=1)
  row=save(f'{role}.npy.gz',data)
  row.update({'source_file':source,'source_decompressed_sha256':sha((ROOT/'sources'/source).read_bytes()),
              'zero_norm_rows':int(np.count_nonzero(norms==0)),
              'integer_accumulation_absolute_bound':bound,'all_source_features_validated':True})
  manifest['arrays'][role]=row
 for seed in range(2026121501,2026121509):
  matrix=np.random.Generator(np.random.PCG64(seed)).standard_normal((617,512),dtype=np.float64).astype('<f8')
  assert np.isfinite(matrix).all()
  manifest['projections'].append({'seed':seed,**save(f'projection-{seed}.npy.gz',matrix)})
 manifest['distinct_pairs']=6238*1559
 manifest['pair_seed_streams']=manifest['distinct_pairs']*8
 manifest['per_arm_pair_seed_threshold_evaluations']=manifest['pair_seed_streams']*2
 (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 print(json.dumps({'complete':True,'gallery':6238,'queries':1559,'features':617,
                   'distinct_pairs':manifest['distinct_pairs'],'projections':8,
                   'zero_vectors':{k:v['zero_norm_rows'] for k,v in manifest['arrays'].items()},
                   'input_npy_hashes':{k:v['npy_sha256'] for k,v in manifest['arrays'].items()}}))
except Exception as error:
 (OUT/'FIRST_PREPARATION_FAILURE.json').write_text(json.dumps({'type':type(error).__name__,'message':str(error)},indent=2)+'\n')
 raise
