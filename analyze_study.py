"""Summarize a complete, independently validated registered comparison."""
from pathlib import Path
import gzip, hashlib, io, json, sys
import numpy as np

ROOT=Path(__file__).resolve().parent
if len(sys.argv)!=3:raise SystemExit('Usage: python analyze_study.py COMPLETE_RUN NEW_ANALYSIS_DIRECTORY')
run=Path(sys.argv[1]);out=Path(sys.argv[2])
assert json.loads((run/'terminal.json').read_text())['complete']
assert json.loads((run/'independent-validation.json').read_text())['passed']
protocol=json.loads((ROOT/'PROTOCOL.json').read_text())
manifest=json.loads((run/'output-manifest.json').read_text())
out.mkdir()
by_key={};source_receipts=[];resolved_counts={};paired_decisions={}
arm_order=['exact']+[f'point_{n}' for n in [64,128,256,512]]+[f'fixed_confidence_{n}' for n in [64,128,256,512]]+['adaptive_confidence']
conf_order=[f'fixed_confidence_{n}' for n in [64,128,256,512]]+['adaptive_confidence']
for si in manifest['seeds']:
 base=run/si['path'];evidence=json.loads((base/'evidence.json').read_text())
 def load_array(name):return np.load(io.BytesIO(gzip.decompress((base/evidence['files'][name]['path']).read_bytes())),allow_pickle=False)
 predictions=load_array('predictions');fallbacks=load_array('fallbacks')
 for ti,t in enumerate(protocol['thresholds']):
  for arm in conf_order:
   pred=np.unpackbits(predictions[arm_order.index(arm),ti],axis=1,bitorder='little')[:,:6238].astype(bool)
   fb=np.unpackbits(fallbacks[conf_order.index(arm),ti],axis=1,bitorder='little')[:,:6238].astype(bool)
   key=(t['id'],arm);counter=resolved_counts.setdefault(key,{'accepted_without_fallback':0,'rejected_without_fallback':0,'undecided_at_final_budget':0})
   counter['accepted_without_fallback']+=int(np.count_nonzero(pred&~fb))
   counter['rejected_without_fallback']+=int(np.count_nonzero(~pred&~fb))
   counter['undecided_at_final_budget']+=int(np.count_nonzero(fb))
 for ti,t in enumerate(protocol['thresholds']):
  c=np.unpackbits(predictions[arm_order.index('adaptive_confidence'),ti],axis=1,bitorder='little')[:,:6238].astype(bool)
  b=np.unpackbits(predictions[arm_order.index('fixed_confidence_512'),ti],axis=1,bitorder='little')[:,:6238].astype(bool)
  reference_item=manifest['truth'];truth_bytes=gzip.decompress((run/reference_item['path']).read_bytes())
  reference=np.load(io.BytesIO(truth_bytes),allow_pickle=False)
  y=np.unpackbits(reference[ti],axis=1,bitorder='little')[:,:6238].astype(bool)
  counter=paired_decisions.setdefault(t['id'],{'fixes':0,'losses':0,'ties':0})
  counter['fixes']+=int(np.count_nonzero((c==y)&(b!=y)))
  counter['losses']+=int(np.count_nonzero((c!=y)&(b==y)))
  counter['ties']+=int(np.count_nonzero((c==y)==(b==y)))
 del predictions,fallbacks,pred,fb,c,b,y,reference
 raw=gzip.decompress((base/'queries.jsonl.gz').read_bytes())
 assert hashlib.sha256(raw).hexdigest()==evidence['files']['queries']['decompressed_sha256']
 for line in raw.splitlines():
  row=json.loads(line);key=(row['threshold'],row['arm'])
  by_key.setdefault(key,[]).append(row)
 source_receipts.append({'seed':si['seed'],'evidence_sha256':si['evidence_sha256']})

def ratio(a,b):return a/b if b else None

def weighted_quantile(hist,p):
 total=sum(hist.values());target=p*total;seen=0
 for value,count in sorted(hist.items()):
  seen+=count
  if seen>=target:return value
 return None

summaries=[]
for (threshold,arm),rows in by_key.items():
 assert len(rows)==8*1559
 total={key:sum(row[key] for row in rows) for key in ['tp','tn','fp','fn','invalid','valid_pairs','examined_bits','xor_bytes_executed','exact_comparisons','exact_scalar_products']}
 positives=total['tp']+total['fn'];negatives=total['tn']+total['fp']
 tpr=ratio(total['tp'],positives);tnr=ratio(total['tn'],negatives)
 hist={}
 if arm=='adaptive_confidence':
  for n in protocol['checkpoints']:hist[n]=sum(row['stop_histogram'][str(n)] for row in rows)
  stages=[{key:sum(row['stages'][i][key] for row in rows) for key in ['active','accepted','rejected']} for i in range(5)]
  for stage,n in zip(stages,protocol['checkpoints']):stage['bits']=n
  assert sum(hist.values())==total['valid_pairs']
 elif arm!='exact':hist[int(arm.rsplit('_',1)[1])]=total['valid_pairs'];stages=None
 else:stages=None
 summaries.append({'threshold':threshold,'arm':arm,**total,'positive_pairs':positives,'negative_pairs':negatives,
  'precision':ratio(total['tp'],total['tp']+total['fp']),'recall':tpr,'specificity':tnr,
  'balanced_accuracy':(tpr+tnr)/2 if tpr is not None and tnr is not None else None,
  'mean_examined_bits':ratio(total['examined_bits'],total['valid_pairs']),
  'fallback_fraction':ratio(total['exact_comparisons'],total['valid_pairs']) if arm.startswith(('fixed_confidence','adaptive')) else None,
  'bit_quantiles':{str(p):weighted_quantile(hist,p) for p in [.25,.5,.75,.9,.95,.99]} if hist else None,
  'stop_histogram':hist or None,'stages':stages,'resolution_counts':resolved_counts.get((threshold,arm))})

rng=np.random.Generator(np.random.PCG64(protocol['bootstrap_seed']))
paired=[]
for threshold in [t['id'] for t in protocol['thresholds']]:
 def grid(arm,key):
  records={(r['seed'],r['query']):r for r in by_key[(threshold,arm)]}
  assert len(records)==8*1559
  return np.asarray([[records[(seed,q)][key] for q in range(1559)] for seed in protocol['seeds']],dtype=np.float64)
 fields=['examined_bits','exact_comparisons','fp','fn']
 diffs={f:grid('adaptive_confidence',f)-grid('fixed_confidence_512',f) for f in fields}
 distributions={f:[] for f in fields}
 for rep in range(protocol['bootstrap_replicates']):
  seed_ids=rng.integers(0,8,size=8);query_ids=rng.integers(0,1559,size=1559)
  for f in fields:distributions[f].append(float(diffs[f][seed_ids][:,query_ids].mean()/6238))
 estimates={}
 for f in fields:
  samples=np.asarray(distributions[f]);estimates[f]={'mean_difference_per_pair':float(diffs[f].mean()/6238),
    'descriptive_percentile_interval_95':np.quantile(samples,[.025,.975]).tolist(),
    'undefined_replicates':int(np.count_nonzero(~np.isfinite(samples))),
    'degenerate':bool(np.ptp(samples)==0)}
 paired.append({'threshold':threshold,'candidate':'adaptive_confidence','comparator':'fixed_confidence_512',
                'metrics':estimates,'paired_correctness':paired_decisions[threshold]})
report={'complete':True,'source_receipts':source_receipts,'queries':1559,'gallery':6238,'distinct_pairs':9725042,
 'seeds':8,'thresholds':2,'pair_seed_threshold_evaluations_per_arm':155600672,
 'arms':summaries,'primary_paired_comparisons':paired,
 'bootstrap':{'replicates':2000,'seed':314159,'resampling':'Query and seed indices independently with replacement, gallery held fixed. Thresholds analyzed separately; common paired rows retained.',
 'scope':'Descriptive corpus uncertainty; shared projection and gallery dependencies remain. Not field-risk confidence, independent-pair inference, or a latency benchmark.'},
 'cost_scope':'Per-arm examined bits are logical isolated budgets. Adaptive XOR bytes and fresh exact scalar products are actual defined kernel counts. Fixed controls physically share a complete512-bit stream across both thresholds and budgets; those physical totals are in run evidence. Projection preprocessing is separate.'}
(out/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
print(json.dumps({'complete':True,'arm_threshold_summaries':len(summaries),'source_seeds':8}))
