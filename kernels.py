"""Execution kernels for the registered angular-sketch comparison."""
import gzip,hashlib,io,json,math
from pathlib import Path
import numpy as np

POPCOUNT=np.asarray([int(i).bit_count() for i in range(256)],dtype=np.uint8)
LOOKS=(32,64,128,256,512)
BUDGETS=(64,128,256,512)
ARMS=('exact',)+tuple(f'point_{n}' for n in BUDGETS)+tuple(f'fixed_confidence_{n}' for n in BUDGETS)+('adaptive_confidence',)
CONFIDENCE_ARMS=tuple(f'fixed_confidence_{n}' for n in BUDGETS)+('adaptive_confidence',)

def read_array(root,item):
 payload=(Path(root)/item['path']).read_bytes()
 assert hashlib.sha256(payload).hexdigest()==item['compressed_sha256']
 raw=gzip.decompress(payload);assert hashlib.sha256(raw).hexdigest()==item['npy_sha256']
 array=np.load(io.BytesIO(raw),allow_pickle=False)
 assert list(array.shape)==item['shape'] and array.dtype.str==item['dtype']
 array.setflags(write=False)
 return array

def write_array(path,array):
 stream=io.BytesIO();np.save(stream,array,allow_pickle=False);raw=stream.getvalue()
 compressed=gzip.compress(raw,compresslevel=6,mtime=0)
 Path(path).write_bytes(compressed)
 return {'path':Path(path).name,'shape':list(array.shape),'dtype':array.dtype.str,
         'npy_sha256':hashlib.sha256(raw).hexdigest(),'compressed_sha256':hashlib.sha256(compressed).hexdigest(),
         'npy_bytes':len(raw),'compressed_bytes':len(compressed)}

def norms(x):
 assert x.dtype.kind=='i' and int(np.max(np.abs(x.astype(np.int64))))<=10000
 assert x.shape[1]*10000**2<2**63
 return np.sum(x.astype(np.int64)**2,axis=1,dtype=np.int64)

def exact_labels(dots,qn,gn,a,b):
 """All products after dot accumulation are Python arbitrary-precision integers."""
 result=np.full(dots.shape,-1,dtype=np.int8)
 for row in range(dots.shape[0]):
  valid=(qn[row]>0)&(gn>0)
  d=dots[row].astype(object)
  decision=(d>=0)&((b*b)*(d*d)>=(a*a)*int(qn[row])*gn.astype(object))
  result[row,valid]=np.asarray(decision[valid],dtype=np.int8)
 return result

def exact_selected(query,gallery,query_norm,gallery_norm,ids,a,b):
 """Compute actual selected dot products; no reference labels enter this function."""
 output=np.empty(len(ids),dtype=np.int8);executed=0
 q=query.astype(np.int64)
 for start in range(0,len(ids),512):
  selected=ids[start:start+512]
  dots=np.sum(gallery[selected].astype(np.int64)*q[None,:],axis=1,dtype=np.int64)
  output[start:start+len(selected)]=exact_labels(dots[None,:],np.asarray([query_norm]),gallery_norm[selected],a,b)[0]
  executed+=len(selected)
 return output,executed

def certified_hashes(x,matrix):
 """Sign of the exact frozen binary64 dot, with exact exceptional evaluation."""
 assert matrix.dtype==np.float64 and np.isfinite(matrix).all()
 nonzero=np.abs(matrix[matrix!=0])
 assert len(nonzero) and float(nonzero.min())>=2.0**-900 and float(nonzero.max())<1024
 d=x.shape[1];assert matrix.shape[0]==d
 floating=x.astype(np.float64)@matrix
 unit=2.0**-53;gamma=np.nextafter((2*d*unit)/(1-2*d*unit),np.inf)
 l1=np.sum(np.abs(x.astype(np.int64)),axis=1,dtype=np.int64).astype(np.float64)
 bound=np.nextafter(gamma*l1[:,None],np.inf)
 bound=np.nextafter(bound*np.max(np.abs(matrix),axis=0)[None,:],np.inf)
 assert np.isfinite(floating).all() and np.isfinite(bound).all()
 bits=floating>=0
 ambiguous=np.argwhere(np.abs(floating)<=bound)
 weights={}
 for row,col in ambiguous:
  col=int(col);row=int(row)
  if col not in weights:
   fractions=[float(value).as_integer_ratio() for value in matrix[:,col]]
   denominator=max(den for _,den in fractions)
   weights[col]=[num*(denominator//den) for num,den in fractions]
  total=sum(int(value)*weight for value,weight in zip(x[row],weights[col]))
  bits[row,col]=total>=0
 packed=np.packbits(bits,axis=1,bitorder='little')
 return packed,{'vectors':len(x),'dimensions':d,'bits_per_vector':matrix.shape[1],
                'projection_scalar_products':len(x)*d*matrix.shape[1],
                'ambiguous_signs_evaluated_exactly':len(ambiguous),
                'roundoff_bound':'gamma(2d)*L1(x)*max_abs_column, outward-rounded; exact binary-rational exceptions'}

def full_prefixes(query_bits,gallery_bits):
 """Shared fixed-control evidence, physically counting each byte once."""
 cumulative=np.zeros((len(query_bits),len(gallery_bits)),dtype=np.uint16)
 values=[];previous=0;executed=0
 for n in LOOKS:
  end=n//8
  xor=np.bitwise_xor(query_bits[:,None,previous:end],gallery_bits[None,:,previous:end])
  cumulative+=POPCOUNT[xor].sum(axis=2,dtype=np.uint16)
  values.append(cumulative.copy());executed+=xor.size;previous=end
 return np.stack(values),executed

def interval_decisions(counts,n,threshold,looks):
 radius=math.sqrt(math.log(2*looks/.01)/(2*n))
 observed=counts/n
 upper=np.minimum(1.0,observed+radius);lower=np.maximum(0.0,observed-radius)
 output=np.full(counts.shape,-1,dtype=np.int8)
 output[upper+1e-12<=threshold]=1
 output[lower-1e-12>threshold]=0
 return output

def fixed_confidence(counts,n,queries,gallery,qn,gn,a,b):
 threshold=math.acos(a/b)/math.pi
 valid=(qn[:,None]>0)&(gn[None,:]>0)
 result=interval_decisions(counts,n,threshold,1);result[~valid]=-1
 fallback=(result<0)&valid;calls=np.zeros(len(queries),dtype=np.int64)
 for row in range(len(queries)):
  ids=np.flatnonzero(fallback[row])
  if len(ids):result[row,ids],calls[row]=exact_selected(queries[row],gallery,qn[row],gn,ids,a,b)
 return result,fallback,calls

def adaptive_confidence(qbits,gbits,queries,gallery,qn,gn,a,b):
 """Only active pairs access the next sketch bytes; no full-prefix evidence argument."""
 nq=len(queries);ng=len(gallery);valid=(qn[:,None]>0)&(gn[None,:]>0)
 active=np.flatnonzero(valid.ravel())
 count=np.zeros(nq*ng,dtype=np.uint16)
 result=np.full(nq*ng,-1,dtype=np.int8);consumed=np.zeros(nq*ng,dtype=np.uint16)
 executed=np.zeros(nq,dtype=np.int64);stages=[];previous=0
 threshold=math.acos(a/b)/math.pi
 for n in LOOKS:
  qr=active//ng;gr=active%ng;end=n//8
  xor=np.bitwise_xor(qbits[qr,previous:end],gbits[gr,previous:end])
  count[active]+=POPCOUNT[xor].sum(axis=1,dtype=np.uint16)
  consumed[active]=n
  executed+=np.bincount(qr,minlength=nq)*(end-previous)
  decisions=interval_decisions(count[active],n,threshold,len(LOOKS))
  stages.append({'bits':n,'active':np.bincount(qr,minlength=nq).tolist(),
                 'accepted':np.bincount(qr[decisions==1],minlength=nq).tolist(),
                 'rejected':np.bincount(qr[decisions==0],minlength=nq).tolist()})
  resolved=decisions>=0;result[active[resolved]]=decisions[resolved]
  active=active[~resolved];previous=end
 fallback=np.zeros(nq*ng,dtype=bool);fallback[active]=True
 calls=np.zeros(nq,dtype=np.int64)
 for row in range(nq):
  ids=active[active//ng==row]%ng
  if len(ids):
   answers,calls[row]=exact_selected(queries[row],gallery,qn[row],gn,ids,a,b)
   result[row*ng+ids]=answers
 consumed=consumed.reshape(nq,ng)
 assert np.array_equal(consumed.sum(axis=1,dtype=np.int64),executed*8)
 return result.reshape(nq,ng),fallback.reshape(nq,ng),consumed,executed,calls,stages

def counts_for_query(prediction,truth):
 invalid=truth<0;valid=~invalid
 assert np.all((prediction[valid]==0)|(prediction[valid]==1)), 'Unresolved valid prediction'
 return {'tp':int(np.count_nonzero((prediction==1)&(truth==1))),
         'tn':int(np.count_nonzero((prediction==0)&(truth==0))),
         'fp':int(np.count_nonzero((prediction==1)&(truth==0))),
         'fn':int(np.count_nonzero((prediction==0)&(truth==1))),
         'invalid':int(invalid.sum()),'valid_pairs':int(valid.sum())}
