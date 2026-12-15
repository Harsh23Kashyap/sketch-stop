"""Check summary totals and bootstrap by multinomial query/seed weights."""
from pathlib import Path
import gzip,json
import numpy as np
r=Path(__file__).resolve().parent;summary=json.loads((r/'analysis-with-paired/summary.json').read_text());protocol=json.loads((r/'PROTOCOL.json').read_text());manifest=json.loads((r/'first-run/output-manifest.json').read_text())
rows={}
for item in manifest['seeds']:
 for line in gzip.decompress((r/'first-run'/item['path']/'queries.jsonl.gz').read_bytes()).splitlines():
  x=json.loads(line);key=(x['threshold'],x['arm']);rows.setdefault(key,{})[(x['seed'],x['query'])]=x
for item in summary['arms']:
 group=list(rows[(item['threshold'],item['arm'])].values())
 for key in ['tp','tn','fp','fn','invalid','valid_pairs','examined_bits','xor_bytes_executed','exact_comparisons','exact_scalar_products']:assert item[key]==sum(x[key] for x in group),(item['arm'],key)
 assert item['valid_pairs']==77800336 and item['invalid']==0
 assert item['tp']+item['fn']==item['positive_pairs'] and item['tn']+item['fp']==item['negative_pairs']
 assert item['mean_examined_bits']==item['examined_bits']/77800336
 if item['resolution_counts']:assert sum(item['resolution_counts'].values())==77800336
 if item['stop_histogram']:assert sum(item['stop_histogram'].values())==77800336
rng=np.random.Generator(np.random.PCG64(314159));checked=0
for paired in summary['primary_paired_comparisons']:
 t=paired['threshold'];deltas={}
 for key in ['examined_bits','exact_comparisons','fp','fn']:
  deltas[key]=np.array([[rows[(t,'adaptive_confidence')][(seed,q)][key]-rows[(t,'fixed_confidence_512')][(seed,q)][key] for q in range(1559)] for seed in protocol['seeds']],dtype=np.int64)
 samples={key:[] for key in deltas}
 for _ in range(2000):
  sw=np.bincount(rng.integers(0,8,size=8),minlength=8).astype(np.int64)
  qw=np.bincount(rng.integers(0,1559,size=1559),minlength=1559).astype(np.int64)
  for key,array in deltas.items():samples[key].append(int(sw@array@qw)/(8*1559*6238))
 for key,array in deltas.items():
  claimed=paired['metrics'][key]
  assert np.isclose(claimed['mean_difference_per_pair'],int(array.sum())/77800336,rtol=0,atol=1e-10)
  assert np.allclose(claimed['descriptive_percentile_interval_95'],np.percentile(samples[key],[2.5,97.5]),rtol=0,atol=1e-10)
  assert claimed['undefined_replicates']==0;checked+=1
 assert sum(paired['paired_correctness'].values())==77800336
print(json.dumps({'passed':True,'arm_threshold_totals_checked':20,'paired_bootstrap_metrics_reconstructed':checked,'bootstrap_replicates_each':2000,'scope':'Independent weighted-bootstrap orchestration and totals; shared NumPy runtime.'}))
