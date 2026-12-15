"""Run the registered full ISOLET corpus. Existing outputs cannot be replaced."""
import os
for variable in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS']:
 if os.environ.get(variable)!='1':raise RuntimeError(f'Set {variable}=1 before launching')
from pathlib import Path
import gzip,hashlib,json,platform,sys,time,traceback
import numpy as np
from kernels import (ARMS,BUDGETS,CONFIDENCE_ARMS,LOOKS,read_array,write_array,norms,
                     certified_hashes,full_prefixes,exact_labels,fixed_confidence,
                     adaptive_confidence,counts_for_query)

ROOT=Path(__file__).resolve().parent
if len(sys.argv)!=2:raise SystemExit('Usage: python run_study.py NEW_OUTPUT_DIRECTORY')
out=Path(sys.argv[1]);out.mkdir()
started=time.monotonic();position={'stage':'preflight'}
try:
 assert np.__version__=='2.4.4'
 freeze=json.loads((ROOT/'INPUT_FREEZE.json').read_text())
 for name,expected in freeze['files'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected,name
 protocol=json.loads((ROOT/'PROTOCOL.json').read_text());manifest=json.loads((ROOT/'inputs/manifest.json').read_text())
 gallery=read_array(ROOT/'inputs',manifest['arrays']['gallery']);queries=read_array(ROOT/'inputs',manifest['arrays']['queries'])
 gn=norms(gallery);qn=norms(queries);nq,ng=len(queries),len(gallery);width=(ng+7)//8
 assert (nq,ng,queries.shape[1])==(1559,6238,617)
 assert protocol['checkpoints']==list(LOOKS) and protocol['fixed_point_budgets']==list(BUDGETS)
 assert protocol['fixed_confidence_budgets']==list(BUDGETS)
 assert protocol['alpha_numerator']==1 and protocol['alpha_denominator']==100 and protocol['numeric_guard']==1e-12
 assert [x['seed'] for x in manifest['projections']]==protocol['seeds']
 (out/'started.json').write_text(json.dumps({'input_freeze_sha256':hashlib.sha256((ROOT/'INPUT_FREEZE.json').read_bytes()).hexdigest(),
  'arms':ARMS,'thresholds':protocol['thresholds'],'queries':nq,'gallery':ng,'seeds':protocol['seeds'],
  'reference_scope':'Exact as-provided feature cosine, not target-letter recognition.'},indent=2)+'\n')
 # Exact reference is separately calculated. No prediction kernel receives these labels.
 truth=np.empty((2,nq,ng),dtype=np.int8)
 for start in range(0,nq,16):
  stop=min(start+16,nq)
  dots=queries[start:stop].astype(np.int64)@gallery.astype(np.int64).T
  for ti,t in enumerate(protocol['thresholds']):truth[ti,start:stop]=exact_labels(dots,qn[start:stop],gn,t['numerator'],t['denominator'])
  if stop%256==0 or stop==nq:print(json.dumps({'event':'reference_progress','queries_complete':stop,'queries_total':nq}),flush=True)
 truth_packed=np.packbits(truth==1,axis=2,bitorder='little')
 outputs={'truth':write_array(out/'truth.npy.gz',truth_packed),'seeds':[]}
 for projection in manifest['projections']:
  seed=projection['seed'];position={'stage':'projection','seed':seed};seed_start=time.monotonic()
  directory=out/f'seed-{seed}';directory.mkdir()
  matrix=read_array(ROOT/'inputs',projection)
  gpack,gstats=certified_hashes(gallery,matrix);qpack,qstats=certified_hashes(queries,matrix)
  prefixes=np.empty((len(LOOKS),nq,ng),dtype='<u2')
  predictions=np.zeros((len(ARMS),2,nq,width),dtype=np.uint8)
  fallback_bits=np.zeros((len(CONFIDENCE_ARMS),2,nq,width),dtype=np.uint8)
  stopping=np.zeros((2,nq,ng),dtype='<u2')
  predictions[0]=truth_packed
  shared_bytes=0;query_rows=[]
  for start in range(0,nq,16):
   stop=min(start+16,nq);position={'stage':'queries','seed':seed,'start':start,'stop':stop}
   fixed,physical=full_prefixes(qpack[start:stop],gpack);shared_bytes+=physical
   prefixes[:,start:stop]=fixed
   for ti,t in enumerate(protocol['thresholds']):
    a,b=t['numerator'],t['denominator'];threshold=float(np.arccos(a/b)/np.pi)
    records={}
    for budget in BUDGETS:
     count=fixed[list(LOOKS).index(budget)]
     point=(count/budget<=threshold).astype(np.int8)
     valid=(qn[start:stop,None]>0)&(gn[None,:]>0);point[~valid]=-1
     arm=f'point_{budget}';predictions[ARMS.index(arm),ti,start:stop]=np.packbits(point==1,axis=1,bitorder='little')
     records[arm]=(point,None,np.zeros(stop-start,dtype=np.int64),None,None)
     arm=f'fixed_confidence_{budget}'
     decision,fb,calls=fixed_confidence(count,budget,queries[start:stop],gallery,qn[start:stop],gn,a,b)
     predictions[ARMS.index(arm),ti,start:stop]=np.packbits(decision==1,axis=1,bitorder='little')
     fallback_bits[CONFIDENCE_ARMS.index(arm),ti,start:stop]=np.packbits(fb,axis=1,bitorder='little')
     records[arm]=(decision,fb,calls,None,None)
    decision,fb,used,xor,calls,stages=adaptive_confidence(qpack[start:stop],gpack,queries[start:stop],gallery,qn[start:stop],gn,a,b)
    arm='adaptive_confidence';predictions[ARMS.index(arm),ti,start:stop]=np.packbits(decision==1,axis=1,bitorder='little')
    fallback_bits[CONFIDENCE_ARMS.index(arm),ti,start:stop]=np.packbits(fb,axis=1,bitorder='little')
    stopping[ti,start:stop]=used;records[arm]=(decision,fb,calls,xor,stages)
    records['exact']=(truth[ti,start:stop],None,np.full(stop-start,ng,dtype=np.int64),None,None)
    for row,qi in enumerate(range(start,stop)):
     for arm in ARMS:
      decision,fb,calls,xor,stages=records[arm]
      record={'seed':seed,'query':qi,'threshold':t['id'],'arm':arm,**counts_for_query(decision[row],truth[ti,qi])}
      if arm=='adaptive_confidence':
       record.update({'examined_bits':int(used[row].sum(dtype=np.int64)),'xor_bytes_executed':int(xor[row]),
        'exact_comparisons':int(calls[row]),'exact_scalar_products':int(calls[row])*617,
        'stop_histogram':{str(n):int(np.count_nonzero(used[row]==n)) for n in LOOKS},
        'stages':[{key:stage[key][row] for key in ['active','accepted','rejected']} for stage in stages]})
      else:
       budget=int(arm.rsplit('_',1)[1]) if arm!='exact' else 0
       record.update({'examined_bits':record['valid_pairs']*budget,'exact_comparisons':int(calls[row]),
                      'exact_scalar_products':int(calls[row])*617,
                      'xor_bytes_executed':0,'fixed_prefix_count_shared':arm!='exact'})
      if fb is not None:assert int(np.count_nonzero(fb[row]))==record['exact_comparisons']
      query_rows.append(record)
   if stop%256==0 or stop==nq:print(json.dumps({'event':'progress','seed':seed,'queries_complete':stop,'queries_total':nq}),flush=True)
  files={}
  for name,array in [('prefix-counts',prefixes),('predictions',predictions),('fallbacks',fallback_bits),('adaptive-stopping',stopping),('gallery-sketches',gpack),('query-sketches',qpack)]:
   files[name]=write_array(directory/f'{name}.npy.gz',array)
  encoded=('\n'.join(json.dumps(row,separators=(',',':')) for row in query_rows)+'\n').encode()
  (directory/'queries.jsonl.gz').write_bytes(gzip.compress(encoded,compresslevel=6,mtime=0))
  files['queries']={'path':'queries.jsonl.gz','decompressed_sha256':hashlib.sha256(encoded).hexdigest(),'records':len(query_rows)}
  evidence={'seed':seed,'files':files,'projection':{'gallery':gstats,'queries':qstats},
    'shared_fixed_prefix_xor_bytes_executed':shared_bytes,'shared_fixed_prefix_bits_executed':shared_bytes*8,
    'sharing_scope':'One complete512-bit stream per pair is shared by all fixed diagnostics, confidence controls and both thresholds. Adaptive XOR is separately executed for each threshold. Per-arm examined_bits are the isolated method prefix budget, not total campaign traffic.',
    'queries':nq,'gallery':ng,'distinct_pairs':nq*ng,'query_records':len(query_rows)}
  (directory/'evidence.json').write_text(json.dumps(evidence,indent=2)+'\n')
  outputs['seeds'].append({'seed':seed,'path':str(directory.relative_to(out)),'evidence_sha256':hashlib.sha256((directory/'evidence.json').read_bytes()).hexdigest()})
  (directory/'runtime.json').write_text(json.dumps({'elapsed_seconds':time.monotonic()-seed_start,'scope':'Descriptive occupied-laptop execution, not a controlled latency benchmark.'},indent=2)+'\n')
  print(json.dumps({'event':'seed_complete','seed':seed,'queries_complete':nq,'seeds_complete':len(outputs['seeds']),'seeds_total':8}),flush=True)
  del prefixes,predictions,fallback_bits,stopping,query_rows,records
 (out/'output-manifest.json').write_text(json.dumps(outputs,indent=2)+'\n')
 terminal={'complete':True,'queries':nq,'gallery':ng,'features':617,'distinct_pairs':nq*ng,'seeds':8,'thresholds':2,'arms':list(ARMS),
  'pair_seed_threshold_evaluations_per_arm':nq*ng*8*2,'invalid_pairs':int(np.count_nonzero((qn[:,None]==0)|(gn[None,:]==0))),
  'input_freeze_sha256':hashlib.sha256((ROOT/'INPUT_FREEZE.json').read_bytes()).hexdigest()}
 (out/'terminal.json').write_text(json.dumps(terminal,indent=2)+'\n')
 (out/'runtime.json').write_text(json.dumps({'python':platform.python_version(),'numpy':np.__version__,'machine':platform.machine(),
  'elapsed_seconds':time.monotonic()-started,'thread_environment':{k:os.environ[k] for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS']},
  'shared_norm_preprocessing_scalar_products':(nq+ng)*617,'scope':'Descriptive occupied-laptop run. No latency improvement claim.'},indent=2)+'\n')
 print(json.dumps({'event':'terminal','complete':True,'seeds':8,'distinct_pairs':nq*ng}),flush=True)
except Exception as error:
 (out/'FIRST_FAILURE.json').write_text(json.dumps({'type':type(error).__name__,'message':str(error),'position':position,'traceback':traceback.format_exc()},indent=2)+'\n')
 raise
