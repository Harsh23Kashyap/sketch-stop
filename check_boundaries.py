"""Authored kernel diagnostics, separate from the frozen ISOLET evaluation."""
import json
import numpy as np
from kernels import norms, exact_labels, certified_hashes, adaptive_confidence

def vector(values):
 out=np.zeros(617,dtype=np.int16);out[:len(values)]=values;return out

checks=[]
for a,b,left,right in [(4,5,[4,3],[5,0]),(9,10,[9,3,3,1],[10,0,0,0])]:
 q=vector(left)[None,:];g=vector(right)[None,:]
 assert exact_labels(q.astype(np.int64)@g.astype(np.int64).T,norms(q),norms(g),a,b)[0,0]==1
 checks.append(f'exact inclusive equality {a}/{b}')
q=vector([1])[None,:];g=np.stack([vector([1]),vector([-1]),vector([0,1]),vector([])])
assert exact_labels(q.astype(np.int64)@g.astype(np.int64).T,norms(q),norms(g),4,5).tolist()==[[1,0,0,-1]]
checks.append('identical, opposite, orthogonal and invalid zero')
# Deliberate cancellation forces the exact binary-rational exceptional path.
matrix=np.ones((617,512),dtype=np.float64);matrix[1,:]=-1
x=np.stack([vector([1,1]),vector([1,2]),vector([2,1])])
packed,receipt=certified_hashes(x,matrix)
assert packed[0].tolist()==[255]*64 and packed[1].tolist()==[0]*64 and packed[2].tolist()==[255]*64
assert receipt['ambiguous_signs_evaluated_exactly']==512
checks.append('exact cancellation sign is nonnegative')
for a,b,expected in [(4,5,[128,32]),(9,10,[256,32])]:
 result,fb,used,xor,calls,stages=adaptive_confidence(np.zeros((1,64),dtype=np.uint8),np.stack([np.zeros(64,dtype=np.uint8),np.full(64,255,dtype=np.uint8)]),q,g[:2],norms(q),norms(g[:2]),a,b)
 assert result.tolist()==[[1,0]] and not fb.any() and calls.tolist()==[0]
 assert used.tolist()==[expected] and xor.tolist()==[sum(expected)//8]
 checks.append(f'physical early stop {a}/{b}')
# Coherent authored non-Gaussian projection fixture: one negative sign per five bits.
matrix=np.ones((617,512),dtype=np.float64);matrix[1,:]=0;matrix[1,::5]=-2
q=vector([5,0])[None,:];g=vector([4,3])[None,:]
qb,_=certified_hashes(q,matrix);gb,_=certified_hashes(g,matrix)
result,fb,used,xor,calls,stages=adaptive_confidence(qb,gb,q,g,norms(q),norms(g),4,5)
assert result.tolist()==[[1]] and fb.tolist()==[[True]] and used.tolist()==[[512]] and calls.tolist()==[1]
checks.append('unresolved 512-bit pair uses fresh exact inclusive fallback')
print(json.dumps({'passed':True,'checks':checks,'scope':'Authored implementation diagnostics only; not corpus outcomes.'},indent=2))
