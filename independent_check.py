"""Complete reconstruction without importing runner, kernel, generator or decision helpers."""
from pathlib import Path
import gzip,hashlib,io,json,math,sys
import numpy as np

ROOT=Path(__file__).resolve().parent
if len(sys.argv)!=2:raise SystemExit('Usage: python independent_check.py COMPLETE_OUTPUT_DIRECTORY')
out=Path(sys.argv[1]);assert not (out/'independent-validation.json').exists(),'Refusing to overwrite checker receipt'
protocol=json.loads((ROOT/'PROTOCOL.json').read_text())
source=json.loads((ROOT/'inputs/manifest.json').read_text())
terminal=json.loads((out/'terminal.json').read_text())
assert terminal['complete'] and terminal['seeds']==8 and terminal['distinct_pairs']==9725042
assert terminal['pair_seed_threshold_evaluations_per_arm']==155600672
assert terminal['input_freeze_sha256']==hashlib.sha256((ROOT/'INPUT_FREEZE.json').read_bytes()).hexdigest()
freeze=json.loads((ROOT/'INPUT_FREEZE.json').read_text())
for name,expected in freeze['files'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected,name
manifest=json.loads((out/'output-manifest.json').read_text())
def load(base,item):
 compressed=(base/item['path']).read_bytes();assert hashlib.sha256(compressed).hexdigest()==item['compressed_sha256']
 raw=gzip.decompress(compressed);assert hashlib.sha256(raw).hexdigest()==item['npy_sha256']
 result=np.load(io.BytesIO(raw),allow_pickle=False)
 assert result.shape==tuple(item['shape']) and result.dtype.str==item['dtype']
 return result
train=load(ROOT/'inputs',source['arrays']['gallery']);query=load(ROOT/'inputs',source['arrays']['queries'])
assert train.shape==(6238,617) and query.shape==(1559,617)
assert max(int(np.abs(train.astype(np.int64)).max()),int(np.abs(query.astype(np.int64)).max()))<=10000
assert 617*10000**2<2**63
train64=train.astype(np.int64);query64=query.astype(np.int64)
# Scalar Python sums for norms; feature-wise outer products for all-pair dots.
gn=np.asarray([sum(int(v)*int(v) for v in row) for row in train],dtype=np.int64)
qn=np.asarray([sum(int(v)*int(v) for v in row) for row in query],dtype=np.int64)
nq,ng=len(query),len(train)
valid=(qn[:,None]>0)&(gn[None,:]>0)
truth=np.full((2,nq,ng),-1,dtype=np.int8)
for start in range(0,nq,16):
 end=min(start+16,nq);products=np.zeros((end-start,ng),dtype=np.int64)
 for feature in range(617):products+=np.multiply.outer(query64[start:end,feature],train64[:,feature])
 for row,qid in enumerate(range(start,end)):
  for ti,t in enumerate(protocol['thresholds']):
   a,b=t['numerator'],t['denominator']
   truth[ti,qid]=np.fromiter(((-1 if qn[qid]==0 or gn[j]==0 else int(int(dot)>=0 and
      b*b*int(dot)*int(dot)>=a*a*int(qn[qid])*int(gn[j]))) for j,dot in enumerate(products[row])),dtype=np.int8,count=ng)
 if end%256==0 or end==nq:print(json.dumps({'event':'independent_reference','queries_checked':end,'queries_total':nq}),flush=True)
assert np.array_equal(load(out,manifest['truth']),np.packbits(truth==1,axis=2,bitorder='little'))
looks=[32,64,128,256,512];budgets=[64,128,256,512]
arms=['exact']+[f'point_{n}' for n in budgets]+[f'fixed_confidence_{n}' for n in budgets]+['adaptive_confidence']
confidence=[f'fixed_confidence_{n}' for n in budgets]+['adaptive_confidence']
assert terminal['arms']==arms

def verify_hashes(values,matrix,claimed):
 # A different reduction primitive from the runner's BLAS matrix multiply.
 computed=np.einsum('ij,jk->ik',values.astype(np.float64),matrix,optimize=False)
 assert np.isfinite(computed).all()
 magnitude=np.abs(matrix);nonzero=magnitude[magnitude!=0]
 assert nonzero.min()>=2.0**-900 and nonzero.max()<1024
 u=2.0**-53;d=values.shape[1]
 factor=np.nextafter((2*d*u)/(1-2*d*u),np.inf)
 scale=np.asarray([sum(abs(int(x)) for x in row) for row in values],dtype=np.float64)
 upper=np.nextafter(np.nextafter(scale[:,None]*factor,np.inf)*magnitude.max(axis=0)[None,:],np.inf)
 signs=computed>=0;uncertain=np.argwhere(np.abs(computed)<=upper)
 rational={}
 for i,j in uncertain:
  i,j=int(i),int(j)
  if j not in rational:
   parts=[value.as_integer_ratio() for value in map(float,matrix[:,j])]
   denominator=max(den for num,den in parts)
   rational[j]=[num*(denominator//den) for num,den in parts]
  signs[i,j]=sum(int(x)*w for x,w in zip(values[i],rational[j]))>=0
 assert np.array_equal(np.packbits(signs,axis=1,bitorder='little'),claimed),'Frozen exact projection signs differ'
 return int(len(uncertain))

def ci_decision(count,n,cutoff,number_of_looks):
 # Independent scalar-radius / vector interval orchestration.
 radius=(math.log(200*number_of_looks)/(2*n))**0.5
 fraction=count.astype(np.float64)/n
 low=np.maximum(0,fraction-radius);high=np.minimum(1,fraction+radius)
 state=np.full(count.shape,-1,dtype=np.int8)
 state[high+0.000000000001<=cutoff]=1
 state[low-0.000000000001>cutoff]=0
 return state

def stats(pred,label):
 return {'tp':int(np.sum((pred==1)&(label==1))), 'tn':int(np.sum((pred==0)&(label==0))),
         'fp':int(np.sum((pred==1)&(label==0))), 'fn':int(np.sum((pred==0)&(label==1))),
         'invalid':int(np.sum(label<0)), 'valid_pairs':int(np.sum(label>=0))}

def pack_equal(actual,prediction):
 assert np.array_equal(actual,np.packbits(prediction==1,axis=1,bitorder='little')),'Saved decision bits differ'

assert [item['seed'] for item in manifest['seeds']]==protocol['seeds']
checked_records=0;checked_pairs=0;seed_receipts=[]
for seed_item,projection in zip(manifest['seeds'],source['projections']):
 seed=seed_item['seed'];assert seed==projection['seed']
 base=out/seed_item['path'];raw=(base/'evidence.json').read_bytes()
 assert hashlib.sha256(raw).hexdigest()==seed_item['evidence_sha256']
 receipt=json.loads(raw);files=receipt['files'];matrix=load(ROOT/'inputs',projection)
 gpack=load(base,files['gallery-sketches']);qpack=load(base,files['query-sketches'])
 gallery_ambiguous=verify_hashes(train,matrix,gpack);query_ambiguous=verify_hashes(query,matrix,qpack)
 assert receipt['projection']['gallery']['projection_scalar_products']==6238*617*512
 assert receipt['projection']['queries']['projection_scalar_products']==1559*617*512
 counts=load(base,files['prefix-counts']);saved_predictions=load(base,files['predictions'])
 saved_fallbacks=load(base,files['fallbacks']);saved_stop=load(base,files['adaptive-stopping'])
 assert counts.shape==(5,nq,ng) and saved_stop.shape==(2,nq,ng)
 text=gzip.decompress((base/files['queries']['path']).read_bytes())
 assert hashlib.sha256(text).hexdigest()==files['queries']['decompressed_sha256']
 rows=[json.loads(line) for line in text.decode().splitlines()]
 mapping={(row['query'],row['threshold'],row['arm']):row for row in rows}
 assert len(mapping)==len(rows)==1559*2*10
 assert receipt['shared_fixed_prefix_xor_bytes_executed']==nq*ng*64
 assert receipt['shared_fixed_prefix_bits_executed']==nq*ng*512
 for start in range(0,nq,8):
  end=min(start+8,nq)
  # Unpack individual mismatch bits and accumulate, rather than byte popcount LUT.
  differing=np.unpackbits(qpack[start:end,None,:]^gpack[None,:,:],axis=2,bitorder='little')
  cumulative=np.cumsum(differing,axis=2,dtype=np.uint16)
  rebuilt=np.moveaxis(cumulative[:,:,[n-1 for n in looks]],2,0)
  assert np.array_equal(rebuilt,counts[:,start:end]),'Saved Hamming prefixes differ'
  for ti,t in enumerate(protocol['thresholds']):
   cutoff=math.acos(t['numerator']/t['denominator'])/math.pi
   label=truth[ti,start:end];allowed=valid[start:end]
   predictions={'exact':label};fallbacks={};consumptions={};stages=[]
   for n in budgets:
    number=rebuilt[looks.index(n)]
    point=(number/n<=cutoff).astype(np.int8);point[~allowed]=-1;predictions[f'point_{n}']=point
    state=ci_decision(number,n,cutoff,1);state[~allowed]=-1
    unresolved=(state==-1)&allowed;state[unresolved]=label[unresolved]
    predictions[f'fixed_confidence_{n}']=state;fallbacks[f'fixed_confidence_{n}']=unresolved
   active=allowed.copy();chosen=np.full(active.shape,-1,dtype=np.int8)
   consumed=np.zeros(active.shape,dtype=np.uint16);xor_count=np.zeros(end-start,dtype=np.int64);prior=0
   for li,n in enumerate(looks):
    pending=active.copy();state=ci_decision(rebuilt[li],n,cutoff,5)
    accept=pending&(state==1);reject=pending&(state==0)
    stages.append({'active':pending.sum(axis=1),'accepted':accept.sum(axis=1),'rejected':reject.sum(axis=1)})
    consumed[pending]=n;xor_count+=pending.sum(axis=1)*(n-prior)//8
    chosen[accept]=1;chosen[reject]=0;active&=~(accept|reject);prior=n
   chosen[active]=label[active]
   predictions['adaptive_confidence']=chosen;fallbacks['adaptive_confidence']=active
   assert np.array_equal(saved_stop[ti,start:end],consumed),'Stopping bits mismatch'
   assert np.array_equal(consumed.sum(axis=1,dtype=np.int64),xor_count*8)
   for arm in arms:pack_equal(saved_predictions[arms.index(arm),ti,start:end],predictions[arm])
   for arm in confidence:assert np.array_equal(saved_fallbacks[confidence.index(arm),ti,start:end],np.packbits(fallbacks[arm],axis=1,bitorder='little'))
   for offset,qid in enumerate(range(start,end)):
    for arm in arms:
     actual=mapping[(qid,t['id'],arm)]
     expected={'seed':seed,'query':qid,'threshold':t['id'],'arm':arm,**stats(predictions[arm][offset],label[offset])}
     calls=int(fallbacks[arm][offset].sum()) if arm in confidence else (ng if arm=='exact' else 0)
     if arm=='adaptive_confidence':
      expected.update({'examined_bits':int(consumed[offset].sum(dtype=np.int64)),'xor_bytes_executed':int(xor_count[offset]),
       'exact_comparisons':calls,'exact_scalar_products':calls*617,
       'stop_histogram':{str(n):int(np.sum(consumed[offset]==n)) for n in looks},
       'stages':[{key:int(stage[key][offset]) for key in ['active','accepted','rejected']} for stage in stages]})
     else:
      budget=0 if arm=='exact' else int(arm.rsplit('_',1)[1])
      expected.update({'examined_bits':expected['valid_pairs']*budget,'exact_comparisons':calls,'exact_scalar_products':calls*617,
                      'xor_bytes_executed':0,'fixed_prefix_count_shared':arm!='exact'})
     assert actual==expected,(seed,qid,t['id'],arm,'Record mismatch')
     assert expected['tp']+expected['tn']+expected['fp']+expected['fn']==expected['valid_pairs']
     checked_records+=1
  checked_pairs+=(end-start)*ng
  if end%256==0 or end==nq:print(json.dumps({'event':'independent_seed_progress','seed':seed,'queries_checked':end,'queries_total':nq}),flush=True)
 seed_receipts.append({'seed':seed,'pairs':nq*ng,'query_records':len(rows),'all_prefixes_decisions_stops_and_counters_match':True,
                       'checker_exact_sign_exceptions':{'gallery':gallery_ambiguous,'queries':query_ambiguous}})
 del counts,saved_predictions,saved_fallbacks,saved_stop,rows,mapping,cumulative,differing
report={'passed':True,'distinct_pairs':nq*ng,'pair_seed_streams_checked':checked_pairs,'query_records_checked':checked_records,
        'per_arm_pair_seed_threshold_evaluations':checked_pairs*2,'seeds':seed_receipts,
        'independence':'No runner/generator/kernel imports; scalar integer norms, feature-wise outer-product dot reduction, separate exact-sign reconstruction and bitwise cumulative Hamming checks.',
        'limitations':'Shares NumPy and Python runtime; counters check defined kernel units, not CPU hardware events or proof of ideal PRNG randomness.'}
assert checked_pairs==77800336 and checked_records==249440
(out/'independent-validation.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'passed':True,'pair_seed_streams_checked':checked_pairs,'query_records_checked':checked_records}),flush=True)
