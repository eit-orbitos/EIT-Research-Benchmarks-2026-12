"""Count local color singlets by adding SU(2) representations, then count qubits."""
from collections import Counter
from itertools import product
import json

# Matter decomposes into two spin-zero irreps and one spin-one-half irrep.
def singlets(legs):
    reps=Counter({0:2,1:1})  # keys are twice the spin
    for _ in range(legs):
        added=Counter()
        for j,mult in reps.items():
            added[j]+=mult         # empty leg
            added[j+1]+=mult       # occupied spin-one-half leg
            if j: added[j-1]+=mult
        reps=added
    return reps[0]

sites=Counter(sum((c>0)+(c<3) for c in xyz) for xyz in product(range(4),repeat=3))
dims={k:singlets(k) for k in sorted(sites)}
width=sum(sites[k]*(dims[k]-1).bit_length() for k in sites)
assert dims=={3:13,4:30,5:72,6:178} and width==384
print(json.dumps(dict(sites=sites,dimensions=dims,local_encoding_qubits=width),sort_keys=True,indent=2))
